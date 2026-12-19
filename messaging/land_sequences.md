# Message Library — Vacant Land (SMS + Email + Direct Mail)

> Mirrors `messaging/sequences.md`'s compliance framing and channel order — same
> reasoning: **direct mail is the primary cold channel** (free mailing address, no
> FTSA/TCPA/CAN-SPAM consent regime), email/social DM are secondary where contact is
> found, SMS + AI-voice are warm-only (after the owner responds = consent). Only
> **A-tier** land leads get mailed — the scoring gate (`config/scoring_land.yaml`)
> controls spend, not volume.
>
> Tone rule: respectful, simple, non-pushy. Land owners are frequently unaware they
> still own the lot, or have simply let it go dormant — never manufacture urgency,
> never claim to know their private situation, never threaten over back taxes.

## Compliance rules (same as house — see messaging/sequences.md for the full text)
- **Direct mail:** no FTSA/TCPA/CAN-SPAM burden. Honest copy, response path, opt-out honored.
- **SMS:** first message identifies sender + property + `Reply STOP to opt out.` Warm-only.
- **Email:** truthful subject/sender, physical address + opt-out footer on every message.

```
--
{{CompanyName}} · {{PhysicalMailingAddress}}
Not interested? Reply "unsubscribe"/text STOP and I won't contact you again.
```

---

## Direct mail (PRIMARY cold channel — A-tier only)

### Postcard (short, high-volume)
> **I'd like to buy your vacant lot near {{PropertyShortAddr}} / in {{Subdivision}}.**
> No survey, no perc test, no clearing needed on your end — I buy land as-is, cash,
> and can close on your timeline.
> **Call or text {{MyName}}: {{Phone}}** · or visit **{{ShortURL}}**
> *Not interested? Text {{Phone}} and I'll take you off my list.*

### Letter (higher response, lower volume)
> Hi {{FirstName}},
>
> My name is {{MyName}} and I buy vacant land here in {{County}}. I'm interested in
> the lot at {{PropertyAddress}} (or near {{Subdivision}}) — as-is, no survey, no
> clearing, no closing costs on your end.
>
> If a simple, no-hassle sale would ever be useful — on whatever timeline works — I'd
> be glad to make you a no-obligation cash offer. If not, no worries at all.
>
> Easiest way to reach me: **call or text {{Phone}}**, or visit {{ShortURL}}.
>
> Warm regards,
> {{MyName}} · {{CompanyName}} · {{Phone}}
> {{PhysicalMailingAddress}}
> *To stop receiving letters, call/text {{Phone}} and I'll remove you.*

### Motivation-tuned opening lines (swap into the letter above)

**Tax-delinquent (gentlest — never threatening, never implies enforcement)**
> "I noticed there may be back taxes owed on the lot near {{PropertyShortAddr}}. A
> simple sale could resolve that without any hassle on your end — happy to talk, no
> pressure at all."

**Absentee / out-of-state owner**
> "I noticed you own a lot in {{Subdivision}}, {{County}} but live in {{OwnerState}} —
> I buy land like this as-is, so you'd never need to visit or deal with it in person."

**Long-held legacy lot**
> "Records show this lot has been in your name since {{Year}} — a lot of owners in
> older subdivisions like {{Subdivision}} forget they still have one. If it's no
> longer useful to you, I'd like to make a no-obligation offer."

**Probate / inherited land (soft, respectful, no rush)**
> "I understand this lot may have passed to you or your family. If selling it as-is
> would ever make things simpler, I'm happy to help — no rush at all."

**HOA/POA dues delinquent**
> "If the {{HOAName}} dues on this lot have become a hassle, a sale can wrap that up
> cleanly — I handle it as part of the purchase."

**Multiple lots, same owner (package angle)**
> "I noticed you own more than one lot in {{Subdivision}} — happy to make an offer on
> all of them together if that's simpler for you."

---

## Email / SMS first-touch (supplementary — where contact is easily found)

**SMS**
> Hi {{FirstName}}, this is {{MyName}} — I buy vacant land in {{County}} and was
> asking about the lot near {{PropertyShortAddr}}. No survey or clearing needed on
> your end. Would you ever consider an offer? Reply STOP to opt out.

**Email**
> Subject: Your lot near {{PropertyShortAddr}}
>
> Hi {{FirstName}},
>
> I'm reaching out about the vacant lot at/near {{PropertyAddress}}. I buy land
> as-is in the area — no survey, no clearing, no closing costs on your end.
>
> Would you be open to a quick conversation about a no-obligation cash offer?
>
> Best,
> {{MyName}}, {{CompanyName}} · {{Phone}}
> [footer]

## Social DM (AI drafts, HUMAN sends manually — same rule as house sequences)
> Hi {{FirstName}} — hope you don't mind the message. I buy vacant land here in
> {{County}} and came across the lot you own near {{PropertyShortAddr}}/in
> {{Subdivision}}. No pressure at all — happy to explain how an as-is cash offer
> would work if you're ever open to it.

---

## Follow-up touches (any sequence — 6–8 over 6–9 months, then annual)
- **Day 7:** "Just circling back on the lot near {{PropertyShortAddr}} — still happy to make a no-obligation offer whenever it's useful."
- **Day 30:** "No worries if the timing isn't right — I'll check back down the road."
- **Day 180 / annual:** "Checking in once more on the lot at {{PropertyShortAddr}}. Still buying land in {{County}} if a simple sale would ever help."

## Reply classification → next action

| Reply intent | Action |
|---|---|
| interested / wants to talk | **STOP cadence. Alert me NOW.** Send booking link, prep call brief. |
| wants to know what it's worth | **Don't quote blind.** Ask diligence questions first (road access? any liens/HOA owed? buildable?), then follow up with a comp-based number. |
| maybe later | Tag, set far-future recheck, exit active cadence. |
| not interested | Soft-close, set annual recheck (unless they say never). |
| STOP / remove / unsubscribe | Suppression list, permanent. Confirm removal. |
| wrong person / already sold | Mark dead, suppress that contact, note it. |
| angry | Suppress immediately, do not re-engage. |
