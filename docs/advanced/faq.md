# FAQ

The questions here come from commentary on Consent Managers under the DPDP Act, including a sceptical article written before the Rules were final. We answer each as plainly as we can, and say where the answer is "this design does not solve that".

## For the Data Principal

**Do I have to use a Consent Manager?**
No. The Act does not require it. A principal can consent directly to a fiduciary. This design supports that case: the fiduciary issues a signed consent record in the same format and the same erasure path applies (`lawful-basis/1`, LBS-001 to LBS-005). A Consent Manager is for the principal who wants one place to see and withdraw consent across many fiduciaries.

**Won't I be confused about which Consent Manager to use? Might I need several?**
You choose your own. The fiduciary connects to its Consent Manager, and the registry lets the two find each other, so you need not match them. A person with two Consent Managers has two independent records, and a fiduciary sees each as a separate consent. That is a real cost of having more than one. The design does not remove it. It does make moving easy: your record is a portable bundle, and a Consent Manager that retires hands its principals to a successor without re-signing anything (`lifecycle/1`, LCY-007 to LCY-010).

**What if the platform is badly built?**
The protocol fixes what the records say and how they are checked, not how an app looks. The Simulator & Verifier and the conformance vectors test behaviour, so a poor implementation can be seen as one. They cannot make an interface pleasant.

**Who pays, and what if my Consent Manager stops?**
Funding is outside the protocol, and the protocol must not depend on any commercial model. What it does guarantee is that your record outlives the Consent Manager. Records are signed, the retired Consent Manager's keys stay published, and the bundle verifies offline. A lapse should never strand your consent records.

## For the Consent Manager

**Won't a Consent Manager need to connect to a huge number of fiduciaries?**
Not one by one. Channels come from the registry and from role rules, so the work grows with the number of participants, not with the number of pairs. Integration is still real work. This design makes it smaller. It does not make it zero, and it does not make adoption certain.

**Without shared standards, isn't integration practically impossible?**
That is the gap this specification tries to fill. It defines the wire format, the signed records, the registry and the tests, and anyone can build to it. If the Board publishes its own standard, the work should map onto it. The conformance vectors would then serve as a check against that standard.

**Might one or two Consent Managers dominate?**
The design has no hub. The specification is open, any party may build a node, and the registry decides who is trusted by the Board's registration decisions, not by the authors of the code. Portable records and an open protocol lower the cost of switching. They cannot prevent a market from concentrating.

**Won't the regulatory burden raise costs?**
The Rules set the burden, not this specification. The protocol carries evidence a Consent Manager needs to meet its duties: the consent record, the notices, access and machine-readable export, and the grievance record. It does not add duties.

## For the Data Fiduciary

**A fiduciary still needs its own consent system. What does a Consent Manager add?**
The fiduciary keeps its own system and its own onboarding and KYC. A Consent Manager does not replace them. It adds a signed, portable record of what the principal agreed to and a way for a withdrawal to reach every system that holds the data, with proof. For a fiduciary that already has its own consent platform, the cost of adding the network is one integration.

**Won't a fiduciary have to integrate with several Consent Managers?**
No. A fiduciary connects to one Consent Manager. That one finds the principal's Consent Manager through the registry. A new Consent Manager joins without any change at the fiduciary.

**If principals use both the direct route and a Consent Manager, how does the fiduciary keep one consistent record?**
Each consent is its own signed artefact with its own chain of events, and each has exactly one writer. A direct consent and a Consent Manager consent are separate artefacts in the same format. The fiduciary sees both and keeps them apart. The protocol does not merge them. Merging is the fiduciary's decision.

**Will fiduciaries trust third parties with data?**
They need not. A Consent Manager never carries personal data. The role lock enforces that, and the Consent Manager holds only identity and consent records. Personal data travels between the fiduciary and its processors, directly.

## Structural questions

**The Act gives Consent Managers a thin role. Don't fiduciaries keep all the real work?**
The Rules, which came after the article that makes this point, give a Consent Manager more. It keeps a record of consents, notices and sharing for at least seven years. It gives the principal access and a machine-readable copy. It must publish a grievance system. It must act in a fiduciary capacity and avoid conflicts of interest (First Schedule Part B items 3, 4, 8, 9, 10; Rule 14(3)) **[LEGAL-REVIEW]**. The protocol supports these. The fiduciary still keeps its own duties.

**Isn't a Consent Manager just an extra layer of friction?**
It can be, if it adds work without adding proof. The test is whether a withdrawal reaches every system and the fiduciary can prove it. The protocol carries consent and erasure evidence, not data fetches, and verification is offline, so it has no per-use toll built in. That does not make the network free to run. Someone must run the registry, the Consent Managers and the nodes.

**Didn't the Account Aggregator framework show how hard this is?**
It showed that consent-based sharing can work at national scale, and that making different aggregators work together afterwards took effort. The lesson we take is about timing: interoperability is cheaper to design in before participants go live. We do not compare the two frameworks, and we do not claim to avoid problems that others have worked hard to solve.

**Would simpler alternatives do better, such as periodic reminders from fiduciaries?**
Reminders with direct links to privacy settings could sit alongside this design. They do not give a principal one place across fiduciaries, and they do not give a fiduciary signed evidence that a withdrawal travelled. Sector-specific intermediaries, for health or insurance, are possible. Whether a registry entry should carry a sector scope is an open question.

**Is this a compliance tool, or a certified implementation?**
Neither. The tools check interoperable behaviour. Part A item 9 of the First Schedule requires a Consent Manager's platform to be independently certified against standards that the Board publishes. These tools cannot provide that.
