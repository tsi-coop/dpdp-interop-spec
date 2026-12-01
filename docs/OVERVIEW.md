# How it works, in plain words

*A proposed protocol, shown in test mode with synthetic data. Not a compliance certification.*

## The problem in one minute

India's data protection law lets a person give, change and withdraw consent through a **Consent Manager**. That is a registered organisation that looks after your consents. The law also says Consent Managers must work with each other.

But there is no agreed way for them to do it. So today:

* Every business would have to connect to every Consent Manager, one by one.
* When you say "stop using my data", there is no reliable way to prove that every system holding it did stop.

This proposal is a common set of rules, so that any Consent Manager and any business can work together, and the proof can be checked by anyone.

## Who is who

Meet Rohan. He checks in at a hotel.

| Who | What they do in the story |
|---|---|
| **Rohan** | The person whose data it is. |
| **Rohan's Consent Manager** | Keeps his choices. Holds a signed record of them. Never holds his name, phone or email. |
| **The hotel** (the "fiduciary") | The organisation that wants to use his data. |
| **The hotel's Consent Manager** | The hotel's own link into the network. |
| **The hotel's processors** | Companies that handle data for the hotel, such as a booking system. |

## The story

1. **Rohan checks in.** The desk gets his *handle*, a bit like an email address for his Consent Manager. The hotel never needs his name to ask for consent.
2. **The hotel asks.** Its request goes to its own Consent Manager, which finds Rohan's in a shared, signed list. This list is the **registry**. Think of it as a phone book that nobody can quietly edit.
3. **Rohan decides.** He sees what the hotel wants. He says yes to check-in verification and no to marketing.
4. **His choice is signed.** His Consent Manager turns the decision into a **signed record**, like a stamped receipt. It travels back to the hotel. Each Consent Manager on the way adds its own signed note: "I passed this on."
5. **The hotel uses the data, only as agreed.** It hands the data to its processors, tied to that consent. The Consent Managers never see the data. They carry the paperwork, not the contents.
6. **Rohan changes his mind.** He withdraws. The hotel stops, deletes, and tells its processors to delete too.
7. **Everyone confirms.** Each processor signs a note: "Deleted." The hotel signs a **receipt** that lists what was deleted and what it must keep by law, such as a tax invoice. The receipt goes back to Rohan's Consent Manager, so Rohan can see it.

## What is a DX Node?

Every party in the story runs one **node**. A node is a small piece of software that sits at the party's door. Think of it as a secure mailroom.

* It **knows who is who.** It checks the registry before it accepts or sends anything.
* It **signs what goes out** and **checks what comes in.** A message that is not properly signed, or comes from someone who should not be sending it, is turned away.
* It **keeps a log** of everything.
* It **has one fixed job.** A node is set up as a Consent Manager, a business or a processor, and cannot step outside that. A Consent Manager's node cannot receive personal data. A processor's node cannot ask for consent.

The node does not decide anything about consent. Beside it sits the party's own **application**, which makes the business decisions: grant, withdraw, delete. The application only ever talks to its own node.

Think of the node as the mailroom and the application as the office. The mailroom makes sure the right letters arrive, from the right people, properly sealed. The office decides what to do with them.

**TSI DX Node** is the software we use for this in the demo. You can run four of them on one computer and watch Rohan's story happen across them. Anyone could build their own node to the same rules.

## Why you can trust the result without trusting anyone

Everything important is **signed**. A signature is like a seal that breaks if anything inside is changed. So anyone holding the records and the public keys can check them, **offline**, with no server and no one's permission.

The check catches, for example:

* A consent that was edited after signing, such as "no" changed to "yes". The signature no longer matches.
* An event removed from the history. Each event carries a fingerprint of the one before, so a gap shows.
* A missing "I passed this on" note. The path is incomplete.

Each failure names the exact rule that broke.

## What it does not do

* It does not store people's data in the middle. Consent Managers hold identity, handles and consent records, never the data content.
* It does not replace the law. It is a technical draft, and the legal review is still open.
* It detects changes. It does not claim to make misuse impossible.
