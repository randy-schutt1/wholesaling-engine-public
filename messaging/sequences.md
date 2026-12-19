# Message Library — SMS + Email by Motivation

> Tone rule: respectful, simple, non-pushy. No fake urgency, no "final notice," no
> pretending to know their private situation, no claiming you already have an offer.
> The goal of every message is **a conversation**, not a close.
>
> **Approval gate:** through Phase 2, nothing sends without my review. Placeholders
> in `{{ }}` are filled per-lead by the agent.

## Compliance rules baked into every template

**SMS (TCPA):**
- First message identifies who I am + the property, and includes opt-out.
- Append: `Reply STOP to opt out.` on the first message of every sequence.
- Never autodial/mass-blast without consent — manual or single-send, low volume.
- Honor STOP instantly → suppression list, permanent.
- Don't text numbers you're not reasonably sure belong to the owner (reassigned-number TCPA risk).

**Email (CAN-SPAM):**
- Truthful "From" + subject. No deception.
- Every email ends with the footer block below (physical address + opt-out).

```
--
{{CompanyName}} · {{PhysicalMailingAddress}}
Not interested? Reply "unsubscribe" and I won't contact you again.
```

---

## Direct mail (PRIMARY cold channel — A-tier only)

> Lowest legal burden: no FTSA/TCPA/CAN-SPAM. Just keep it honest (no fake "official
> notice"/urgency), include a response path, and suppress on request. Every piece must
> carry: a **call/text number**, a **short URL or QR** to the booking/form page, and a
> small **opt-out line** ("Don't want these? Call/text {{Phone}} and I'll remove you").
> Only **A-tier** leads mail (quality gate = `scoring.yaml` `mail_policy.min_tier_to_mail`).

### Postcard (short, high-volume)
> **I'd like to buy your house at {{PropertyShortAddr}} — as-is.**
> No repairs, no cleanout, no agent fees, no listing. I'm a local buyer and can close on
> your timeline (or just give you a no-obligation cash offer to consider).
> **Call or text {{MyName}}: {{Phone}}** · or visit **{{ShortURL}}**
> *Not interested? Text {{Phone}} and I'll take you off my list.*

### Letter (yellow-letter style — higher response, lower volume)
> Hi {{FirstName}},
>
> My name is {{MyName}} and I'm a local home buyer here in {{City}}. I'm interested in
> buying the property at {{PropertyAddress}} as-is — meaning you wouldn't need to make
> any repairs, clean it out, list it, or pay agent commissions.
>
> If a simple, as-is sale would be helpful to you — on whatever timeline works — I'd be
> glad to make you a no-obligation offer. If not, no worries at all.
>
> The easiest way to reach me is to **call or text {{Phone}}**, or visit {{ShortURL}}.
>
> Warm regards,
> {{MyName}} · {{CompanyName}} · {{Phone}}
> {{PhysicalMailingAddress}}
> *To stop receiving letters, call/text {{Phone}} and I'll remove you.*

### Motivation tweaks (swap the opening line)
- **Absentee:** "I noticed you own {{PropertyShortAddr}} but live elsewhere — managing a property from a distance is a hassle, and I make it simple."
- **Vacant:** "I noticed {{PropertyShortAddr}} appears to be sitting empty — if the upkeep has become a burden, I can take it off your hands as-is."
- **Tired landlord:** "If being a landlord at {{PropertyShortAddr}} has run its course — tenants, repairs, turnover — I buy as-is, tenants and all."
- **Probate/inherited (gentle):** "I understand {{PropertyShortAddr}} may have passed to your family. If selling it as-is would make things simpler, I'm here to help — no rush."
- **Code violation:** "Code issues at {{PropertyShortAddr}} can be costly to fix. I buy as-is, so the repairs would be my problem, not yours."

## Shared first-touch (when motivation is unknown / generic absentee)

**SMS — Touch 1**
> Hi {{FirstName}}, this is {{MyName}} — I buy houses in {{City}} and was asking about {{PropertyShortAddr}}. No repairs or listing needed on your end. Would you ever consider an offer? Reply STOP to opt out.

**Email — Touch 1**
> Subject: {{PropertyShortAddr}}
>
> Hi {{FirstName}},
>
> I'm reaching out about the property at {{PropertyAddress}}. I buy homes in the area as-is, and wanted to ask if you'd consider an offer — no repairs, no cleanout, no listing, no pressure.
>
> Would you be open to a quick conversation this week?
>
> Best,
> {{MyName}}, {{CompanyName}} · {{Phone}}
> [footer]

---

## Absentee owner

**Angle:** convenience, no out-of-area hassle, no tenants/repairs to manage remotely.

**SMS**
> Hi {{FirstName}}, this is {{MyName}}. I noticed you own {{PropertyShortAddr}} but live elsewhere. I buy as-is so you'd skip repairs and listing from a distance. Open to an offer? Reply STOP to opt out.

**Email subject options:** `{{PropertyShortAddr}} — as-is offer` · `Quick question about {{PropertyShortAddr}}`

---

## Vacant property

**Angle:** carrying cost, security/vandalism risk, stop the bleed.

**SMS**
> Hi {{FirstName}}, {{MyName}} here. {{PropertyShortAddr}} looks like it's sitting empty — those carrying costs add up. I buy as-is and can close on your timeline. Worth a quick chat? Reply STOP to opt out.

---

## Tired landlord (eviction filed)

**Angle:** tenant/repair fatigue, exit without fixing or re-renting.

**SMS**
> Hi {{FirstName}}, this is {{MyName}}. Being a landlord at {{PropertyShortAddr}} can wear you out. I buy as-is — tenants, repairs, all of it handled. Ever think about selling? Reply STOP to opt out.

---

## Probate / inherited

**Angle:** respect first, simplicity, help with as-is sale + cleanout. Soft, never pushy.

**SMS**
> Hi {{FirstName}}, this is {{MyName}}. I understand {{PropertyShortAddr}} may have passed to family. If selling it as-is would make things simpler, I'm happy to help — no rush. Reply STOP to opt out.

**Email tone:** lead with condolences/respect, offer to make the as-is sale and cleanout easy, explicitly "no rush, whenever the family is ready."

---

## Code violation

**Angle:** as-is solution, no repair requirement, take the city pressure off.

**SMS**
> Hi {{FirstName}}, {{MyName}} here. Code issues at {{PropertyShortAddr}} can be a headache to fix. I buy as-is, so you wouldn't need to make repairs. Want to talk options? Reply STOP to opt out.

---

## Tax delinquent

**Angle:** quiet, respectful, "a sale could resolve it" — never threatening.

**SMS**
> Hi {{FirstName}}, this is {{MyName}}. I buy homes in {{City}} as-is and can close quickly if that's ever useful for {{PropertyShortAddr}}. No pressure — just reach out anytime. Reply STOP to opt out.

---

## Pre-foreclosure (lis pendens) — HANDLE WITH CARE

**Angle:** maximum empathy, options not pressure. **Florida foreclosure-rescue rules
and timing are sensitive — attorney-reviewed copy only before sending.**

**SMS**
> Hi {{FirstName}}, this is {{MyName}}, a local buyer. If selling {{PropertyShortAddr}} as-is would help you move forward, I'd be glad to talk through options — no pressure either way. Reply STOP to opt out.

---

## Social DM (cold touch — AI drafts, HUMAN sends manually)

> ⚠️ Never automate DMing — platforms ban it fast. AI finds the profile + drafts;
> you paste-and-send from a real account. Verify it's the right person first (photo,
> location, name match) — wrong-person DMs burn trust and the account.

Keep it shorter and more casual than email — it's a DM, not a letter. No links in the
first message (links tank deliverability/trust in DMs).

**Generic / absentee**
> Hi {{FirstName}} — hope you don't mind the message. I'm a local buyer here in {{City}} and I came across your place on {{PropertyShortAddr}}. I buy as-is and wondered if you'd ever consider an offer. No pressure at all — happy to explain how it works if you're open to it.

**Probate / inherited (soft)**
> Hi {{FirstName}} — I understand the property on {{PropertyShortAddr}} may have come to your family. If selling it as-is would ever make things simpler, I'd be glad to help, no rush. Totally understand if not.

**Tired landlord**
> Hi {{FirstName}} — local buyer here. Saw you own {{PropertyShortAddr}}. If being a landlord there ever gets to be more hassle than it's worth, I buy as-is (tenants/repairs and all). Worth a quick chat sometime?

*After they reply on social, move the conversation toward a call/booking — and once
they share a number/opt in, SMS + AI-voice become available (now consented).*

## Follow-up touches (any sequence)

Vary lightly; never guilt-trip. Examples:
- **Touch 3 (Day 7):** "Hi {{FirstName}}, just circling back on {{PropertyShortAddr}} — still happy to make a no-obligation as-is offer whenever you're open to it."
- **Touch 5 (Day 30):** "No worries if the timing isn't right — I'll check back down the road. If anything changes on {{PropertyShortAddr}}, I'm here."
- **Touch 8 (Day 180) / annual:** "Hi {{FirstName}}, checking in once more on {{PropertyShortAddr}}. Still buy as-is in {{City}} if a simple sale would ever help."

## Reply classification → next action (for the agent)

| Reply intent | Action |
|---|---|
| interested / wants to talk | **STOP cadence. Alert me NOW.** Send booking link, prep call brief. |
| wants a price | Don't quote blind — ask 2 condition questions + book a call. |
| maybe later | Tag, set far-future recheck, exit active cadence. |
| not interested | Soft-close, set annual recheck (unless they say never). |
| STOP / remove / unsubscribe | Suppression list, permanent. Confirm removal. |
| wrong person / already sold | Mark dead, suppress that contact, note it. |
| angry | Suppress immediately, do not re-engage. |
