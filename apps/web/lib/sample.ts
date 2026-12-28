// Onboarding sample: a fictional wire-recall email. Same text as tests/fixtures/wire_recall.txt.
export const SAMPLE_NAME = "sample-wire-recall.txt";
export const SAMPLE_TEXT = `From: Priya Raman <priya.raman@northgate-mail.com>
Subject: Wire recall request - acct ending 4471

Hi team, please recall the wire sent on March 3, 2026 from account 0049821774471 (routing 021000021)
to IBAN GB82WEST12345698765432 at Royal Bank of Canada. The beneficiary, Daniel Okafor, is a 52-year-old
retired teacher in Boise. Priya's card 4111 1111 1111 1111 was also flagged. Call me at (415) 555-0199.
SSN on file: 123-45-6789. Thanks, Priya Raman, Northgate Capital Partners`;

/** Extra examples offered on the empty workspace. All values are made up. */
export const EXAMPLES: { label: string; name: string; text: string }[] = [
  { label: "HR letter", name: "example-offer-letter.txt", text: `Dear Maya Okafor,

We are pleased to offer you the role of Operations Analyst at Northwind Trading Ltd.
Your first day is 3 March 2027 and your pay will go to GB29 NWBK 6016 1331 9268 19.
Please confirm your National Insurance number (AB 12 34 56 C) and home address, 14 Alder Court, Leeds LS1 4AB.

Kind regards,
Tom Ashby
people@northwind.example | 0113 496 0182` },
  { label: "Legal note", name: "example-settlement-note.txt", text: `Without prejudice

Claimant: Daniel Reyes, born 9 July 1984, of 22 Birch Lane, Bristol BS1 5TR.
Respondent: Harbour Logistics Ltd.
Mr Reyes agrees to settle the claim, with payment to account 31926819, sort code 60-16-13.
Contact for the claimant: daniel.reyes@mailbox.example, 07700 900482.

Signed: Helen Cho, solicitor, 12 January 2027` },
  { label: "Payment dispute", name: "example-payment-dispute.txt", text: `From: Priya Raman <priya.raman@northgate-mail.example>
Subject: Charged twice

My card 4111 1111 1111 1111 was charged twice on 3 March 2027.
Please refund account 0049821774471 (routing 021000021) and call me on (415) 555-0199.
Priya` },
];
