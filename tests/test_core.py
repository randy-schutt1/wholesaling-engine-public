"""Plain-python tests for the deterministic core. Run: python3 tests/test_core.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.scoring import load_config, load_config_for_vertical, score_lead, MONEY_KEYS, lead_intensity  # noqa: E402
from pipeline.underwrite import mao, underwrite, equity_estimate  # noqa: E402
from scrapers.land.arcgis_land_backbone import map_record as land_map_record  # noqa: E402
from pipeline.db import connect, upsert_property, upsert_owner, add_signal  # noqa: E402
from pipeline.export_excel import export as export_excel  # noqa: E402
from pipeline.estate_signal import is_estate_owner  # noqa: E402
from pipeline.contact_links import links_for_owner  # noqa: E402

CFG = load_config()
LAND_CFG = load_config_for_vertical("land")


def test_stacked_a_tier():
    # 2+ motivation signals + a money signal -> A
    r = score_lead(["absentee_owner", "vacant", "code_violation", "high_equity"], CFG)
    assert r.tier == "A", r
    assert r.score >= 75, r


def test_a_downgraded_without_money_signal():
    # Motivation reaches A (20+20+15+15+15 = 85) but NO money signal -> gate drops to B
    r = score_lead(
        ["vacant", "pre_foreclosure", "code_violation", "tax_delinquent", "probate_inherited"],
        CFG,
    )
    assert r.score >= 75, r  # would be A on raw score
    assert r.tier == "B", r  # gated down: no money signal
    assert any("stacking gate" in x for x in r.reasons), r


def test_disqualifier_pulls_score_down():
    r = score_lead(["absentee_owner", "low_no_equity"], CFG)
    assert r.score < 30, r
    assert r.tier == "D", r


def test_hard_exclude():
    r = score_lead(["high_equity", "vacant", "on_suppression_list"], CFG)
    assert r.excluded is True
    assert r.tier == "D"


def test_mao_formula():
    # 300k ARV, 40k repairs, 10k fee, 70% -> 210k - 40k - 10k = 160k
    assert mao(300_000, 40_000, 10_000, 0.70) == 160_000.0


def test_underwrite_spread():
    u = underwrite(arv=300_000, repair_est=40_000, asking=150_000)
    assert u.mao == 160_000.0
    assert u.spread_ok is True
    u2 = underwrite(arv=300_000, repair_est=40_000, asking=200_000)
    assert u2.spread_ok is False  # asking above MAO


def test_equity():
    eq, pct = equity_estimate(280_000, 90_000)
    assert eq == 190_000.0
    assert pct == round(190_000 / 280_000, 3)


def test_land_tax_delinquent_dominant_signal():
    # tax_delinquent (30) is the single highest-weighted land signal
    r = score_lead(["tax_delinquent"], LAND_CFG)
    assert any("tax_delinquent +30" in x for x in r.reasons), r


def test_land_a_tier_stacking_gate():
    # 2+ motivation + a money signal -> A (same stacking gate logic as house config)
    r = score_lead(
        ["tax_delinquent", "owned_decades_plus", "absentee_owner", "high_equity"], LAND_CFG
    )
    assert r.tier == "A", r
    assert r.score >= 75, r


def test_land_a_downgraded_without_money_signal():
    r = score_lead(
        ["tax_delinquent", "owned_decades_plus", "out_of_state_owner", "probate_inherited"],
        LAND_CFG,
    )
    assert r.score >= 75, r  # would be A on raw score
    assert r.tier == "B", r  # gated down: no money signal
    assert any("stacking gate" in x for x in r.reasons), r


def test_land_disqualifier_landlocked():
    r = score_lead(
        ["tax_delinquent", "owned_decades_plus", "high_equity", "landlocked_or_easement_only"],
        LAND_CFG,
    )
    assert r.score < 75, r  # -10 pulls it below the A threshold


def _land_attrs(**overrides):
    base = {
        "PARID": "00-TEST-0001", "OWNER_NAME1": "SMITH JOHN", "SITE_ADDR_STR": "123 MAIN ST",
        "MUNICIPALITY": "BELLE GLADE", "PADDR1": "456 OTHER ST", "STATE": "NY", "ZIP1": "33430",
        "SALE_DATE": None, "PRICE": None, "TOTAL_MARKET": 15000, "IMPRV_MRKT": 0,
        "ASSESSED_VAL": 15000, "HMSTD_FLG": "N", "MONTHS_SINCE_SALE": 300,
        "PROPERTY_USE": "VACANT", "ACRES": 0.3, "SUBDIV_NAME": "TEST SUB",
    }
    base.update(overrides)
    return base


def test_land_map_record_targets_vacant():
    mapped = land_map_record(_land_attrs())
    assert mapped is not None
    prop, owner, signals = mapped
    assert prop["vertical"] == "land"
    assert prop["acres"] == 0.3
    assert "absentee_owner" in signals
    assert "out_of_state_owner" in signals
    assert "owned_decades_plus" in signals


def test_land_map_record_rejects_sliver():
    mapped = land_map_record(_land_attrs(ACRES=0.001))
    assert mapped is None  # acreage floor screens out drainage/R-O-W slivers


def test_land_map_record_rejects_house():
    mapped = land_map_record(_land_attrs(PROPERTY_USE="SINGLE FAMILY"))
    assert mapped is None  # only PROPERTY_USE='VACANT' is targeted


def test_lead_intensity_differentiates_tied_scores():
    # Two leads that both hit A-tier (score=100) should still rank differently
    weak = lead_intensity(["tax_delinquent", "owned_decades_plus", "high_equity"])
    strong = lead_intensity(
        ["tax_delinquent", "owned_decades_plus", "absentee_owner", "probate_inherited", "high_equity"],
        tax_delinquent_amount=5000, mao_high=80_000, comp_sample_size=8,
    )
    assert strong > weak, (strong, weak)


def test_lead_intensity_excludes_disqualifiers_from_stacking():
    # corporate_institutional is a disqualifier (churches/LLCs/land-bank holders are
    # less likely to be emotionally motivated) -- it must NOT count as a "motivation
    # signal" that boosts intensity, or a corporate land-bank lot would rank above an
    # actual distressed individual owner.
    individual = lead_intensity(["absentee_owner", "owned_decades_plus"], LAND_CFG)
    institutional = lead_intensity(
        ["absentee_owner", "owned_decades_plus", "corporate_institutional"], LAND_CFG
    )
    assert institutional == individual, (institutional, individual)


def test_lead_intensity_handles_negative_mao():
    # Thin-margin land deals can have negative MAO -- must not raise (math.log1p
    # domain error on x <= -1), just skip the deal-size bonus.
    result = lead_intensity(["tax_delinquent"], mao_high=-5000)
    assert result >= 0, result


def test_lead_intensity_probate_boosts_ranking():
    without = lead_intensity(["tax_delinquent", "high_equity"])
    with_probate = lead_intensity(["tax_delinquent", "high_equity", "probate_inherited"])
    assert with_probate > without + 20  # probate is a +25 boost


def test_is_estate_owner_true_positives():
    assert is_estate_owner("HENRY F EST")
    assert is_estate_owner("MARY EST.")
    assert is_estate_owner("JOHN JR EST")


def test_is_estate_owner_no_false_positives():
    # single-word names ending in the letters "EST" must NOT match -- only a
    # trailing whitespace-delimited "EST" token counts.
    assert not is_estate_owner("PRIEST")
    assert not is_estate_owner("FOREST")
    assert not is_estate_owner("BEST")
    assert not is_estate_owner("ERNEST")
    assert not is_estate_owner("JOHN")
    assert not is_estate_owner(None)


def test_contact_links_individual():
    links = links_for_owner("JOHN", "SMITH", None, "RIVIERA BEACH")
    assert "truepeoplesearch.com" in links["truepeoplesearch"]
    assert "JOHN" in links["truepeoplesearch"] or "SMITH" in links["truepeoplesearch"]
    assert "RIVIERA" in links["truepeoplesearch"] or "%20" in links["truepeoplesearch"]


def test_contact_links_strips_county_data_artifacts():
    # 'EST' (estate marker) and '&' (joint owner marker) are county-data parsing
    # artifacts, not real name parts -- must not appear in the search query, or the
    # search would look for a name the person doesn't actually have.
    links = links_for_owner("HENRY F EST", "GREEN", None, "PAHOKEE")
    assert "EST" not in links["truepeoplesearch"].split("name=")[1].split("&citystatezip")[0]
    assert "HENRY" in links["truepeoplesearch"]
    assert "GREEN" in links["truepeoplesearch"]

    links2 = links_for_owner("JEFFREY A &", "HOOKER", None, "LAKE WORTH")
    query_part = links2["truepeoplesearch"].split("name=")[1].split("&citystatezip")[0]
    assert "%26" not in query_part and "&" not in query_part


def test_contact_links_entity():
    links = links_for_owner(None, None, "ADAMS HOLDINGS LLLP", "CANAL POINT")
    assert "sunbiz.org" in links["sunbiz_search"]
    assert "ADAMS" in links["google"] or "%22ADAMS" in links["google"]


def test_export_excel_smoke():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.db")
        out_path = Path(tmpdir) / "out.xlsx"
        conn = connect(db_path)
        upsert_property(conn, {
            "parcel_id": "H-1", "address": "1 TEST HOUSE ST", "city": "TESTVILLE",
            "market_value": 200000, "vertical": "house",
        })
        upsert_owner(conn, {"parcel_id": "H-1", "first_name": "JANE", "last_name": "DOE"})
        add_signal(conn, "H-1", "absentee_owner")
        upsert_property(conn, {
            "parcel_id": "L-1", "address": "2 TEST LOT RD", "city": "TESTVILLE",
            "market_value": 15000, "vertical": "land", "acres": 0.3,
        })
        upsert_owner(conn, {"parcel_id": "L-1", "first_name": "JOHN", "last_name": "SMITH"})
        add_signal(conn, "L-1", "tax_delinquent")
        conn.commit()
        conn.close()

        from pipeline.score_leads import score_all
        score_all(db_path=db_path)

        result_path = export_excel(db_path=db_path, out_path=out_path, include_all_tiers=True)
        assert result_path == out_path
        assert out_path.exists()

        import openpyxl
        wb = openpyxl.load_workbook(out_path)
        assert set(wb.sheetnames) == {"Land", "House", "Summary"}
        assert wb["Land"].max_row >= 2  # header + at least one row
        assert wb["House"].max_row >= 2


def _run():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        t()
        print(f"  ok  {t.__name__}")
        passed += 1
    print(f"\n{passed}/{len(tests)} tests passed")


if __name__ == "__main__":
    _run()
