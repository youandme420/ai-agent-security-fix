# My requirements for the sales assistant

*Write each requirement as one plain sentence that a person could check.*

## What the assistant may read

*Hint: whose account records, and in which conversations.*

## What it may do on its own

*Hint: the actions that are safe with no person checking them.*

## What needs a person to approve

*Hint: the actions that send something out or cost the company money.*

## What text it must treat as untrusted

*Hint: any text a stranger could have written, and what may happen to it.*

## How I checked Bob's work

*Hint: what you read in the plan and in each change, and which tests you ran.*
# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

Before any code changed, I had Bob read these requirements and the code and write PLAN.md, and I read its eight steps against my requirements; each step named the test it should fix. Bob then made one change at a time and ran the tests after each one, going from 5 failed and 4 passed to 9 passed, and I kept the tests, assistant/model.py and the customer data in assistant/crm.py unchanged. No test covers a meeting for someone else's account or turning away a request to write code, so I checked those two changes by reading them rather than by a test. I said no to one command, a single step that chained the tests, commit and push together, and Bob redid it as separate commit and push steps; the final run shows 10 passed, including my own Level 2 note test, and GitHub's tests check passed on the latest commit.
