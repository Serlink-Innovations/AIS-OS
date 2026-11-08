# AIS-OS Intake

This is the source-of-truth file for your AIOS. Fill it in by typing, voice-pasting (Wispr Flow / OS dictation), or running `/onboard` for a guided conversation. Whichever mode, this file is what `/onboard` reads to scaffold your Day-1 setup.

**Hard cap: 7 questions.** Each answerable in under 60 seconds. Don't overthink — you can edit and re-run `/onboard` any time.

---

## Q1 — Who are you, what do you sell, who do you sell it to?

Identity, offer, ICP. One paragraph each is fine.

```
My name is Kaleb, and I am the founder of Serlink Innovations Ltd. I provide technology solutions to small and medium-sized enterprises (SMEs) in Trinidad and Tobago, specializing in web and app development.

Recently, I have expanded my services to include ERPNext setup, configuration, customization, and training packages. My web and app development services primarily target SMEs looking to establish or improve their digital presence. My ERPNext services are geared toward a broader range of businesses, particularly small and growing companies with approximately 3 to 30 employees.

These businesses often rely on multiple applications and disconnected systems to manage their day-to-day operations. Through ERPNext, I help them consolidate their business processes into a more centralized and efficient system, with the appropriate setup, configuration, and training to support successful adoption.
```

---

## Q2 — Paste 1-2 things you've written recently. Don't edit them.

An email, a LinkedIn post, a DM, a doc — anything that sounds like you when you're not trying. **Paste verbatim.** Do not type these mid-conversation with Claude — chat-shaped samples are worse than no samples (voice contamination).

```
Goodnight,

Apologies for the late submission. I've attached the new revised proposal for your review.

The document includes a detailed breakdown of pricing, deliverables, and project phases. All pricing reflects current market rates and the scope of work outlined within the proposal.

Should you have any questions or require any adjustments, please feel free to reach out. If everything is acceptable, you may complete the signature section within the proposal and return the signed copy so we can proceed with the next steps.

I look forward to your feedback.
```

```
Give me a budget you guys are looking at, and I can reevaluate and give you a price breakdown of initial cost outside of the build. I'm moving, so what I sent was just a draft proposal. Hence, I said anything can be adjusted based on your needs.
```

---

## Q3 — What are your 2-3 biggest priorities for the next 90 days?

Quarterly priorities. Not yearly aspirations. Things that, if not done by July, would make you say "I wasted Q2."

```
1. Properly set up the business and make it operationally sound by establishing necessary business processes and workflows and addressing outstanding legal, compliance, and administrative requirements.
2. Acquire at least 10 clients, prioritizing clients for the ERPNext services because they align closely with the business's strategic focus.
```

---

## Q4 — Where does revenue actually land, and where is it tracked?

Multiple answers OK. Stripe? Skool? GoHighLevel? QuickBooks? A spreadsheet?

```
Revenue will be deposited directly into the business bank account and tracked through the ERPNext Accounts module, which provides comprehensive and detailed financial tracking and reporting.
```

---

## Q5 — Where do you talk to customers, your team, and the outside world day-to-day?

Email (which one — Gmail / Outlook)? Slack? Teams? DMs (Skool / Discord / iMessage)? Phone?

```
For day-to-day communication with customers, I primarily use WhatsApp, as it is one of the most widely used communication platforms in Trinidad and Tobago.

At present, I am the sole team member. However, Slack has been set up as the internal communication platform and can be used as the team grows.

For external contacts and business communications, I use email, social media, and Microsoft Teams, depending on the nature and requirements of the engagement.
```

---

## Q6 — Where do meeting recordings, notes, and important docs live?

Granola? Otter? Fireflies? Google Drive? Notion? Dropbox? A folder on your desktop you keep meaning to organize?

```
Currently, important business documents are stored within ERPNext, which serves as the business's primary management system. Notes and meeting recordings will be stored in OneDrive for record-keeping, while Notion will be used specifically for taking and organizing notes.
```

---

## Q7 — What's the one task that eats your week, and where do you currently track work?

The single biggest time-suck or recurring drudgery. Plus where tasks/projects live (ClickUp / Asana / Linear / Notion / a notebook).

```
The biggest time-consuming area at the moment is establishing the business processes and workflows. Since the company is new and currently has only one active member, setting up roles, responsibilities, processes, and other operational requirements can be tedious, particularly as I am still determining where to start and how best to structure them.

Once the operational foundation is in place, client acquisition will likely be another key challenge. I am relatively new to marketing and lead generation, so developing an effective and consistent approach to attracting and converting potential clients will require additional time and learning.

Moving forward, I will track tasks and projects using the Project Management module within ERPNext, allowing me to better organize, monitor, and manage ongoing work.
```

---

When this file is filled, run `/onboard` (or re-run it) and the wizard will scaffold your Day-1 file set: `context/`, `references/voice.md`, populated `connections.md`, and a filled `CLAUDE.md`.
