# MEL

MEL is the FileMaker system a medical physics consulting business uses to schedule equipment inspections and other physics services for healthcare clients, record the work, and bill for it.

## Customers and places

**Client**:
The organization that buys services and pays for them, such as a hospital system. A **Client** owns one or more **Facilities**.
_Avoid_: Customer, account, company

**Facility**:
A physical site belonging to a **Client** where **Assets** are located and work is done.
_Avoid_: Location, site, hospital

**Department**:
A unit inside a **Facility**, such as radiology, that **Assets** can be assigned to.
_Avoid_: Unit, ward

**Contact**:
A person at a **Client**, **Facility**, or on one **Asset** who receives reports or invoices, or who manages or schedules the **Asset**.
_Avoid_: Customer contact, recipient

**Cost Center**:
A **Client**'s internal accounting bucket, which **Tickets** can be charged to and **Invoices** can name.
_Avoid_: Profit center (the older name for the same thing)

## Equipment

**Asset**:
A single piece of medical imaging or radiation equipment at a **Facility**, identified by its type, make, model, serial number and room.
_Avoid_: Equipment, unit, device, machine

**Asset Type**:
The kind of equipment an **Asset** is, such as CT scanner, mammography unit or C-arm. Types are grouped into **Asset Categories**.
_Avoid_: Modality

**Asset Category**:
A broad grouping of **Asset Types** (X-Ray, CT, MR, Nuc Med, Mammo, Ultrasound, Whole Body Scanner, and others) used for rates and reports.

**Inspection Frequency**:
How often an **Asset** must be tested: weekly, monthly, quarterly, semi-annual, annual or biennial.
_Avoid_: Schedule, interval

**Inspection Due**:
The month and year an **Asset** is next owed a test, derived from its last full test and its **Inspection Frequency**.
_Avoid_: Due date

## Work

**Consultant**:
A physicist who performs work for **Clients** and is assigned to **Tickets**. A **Client** or **Asset** has a primary and a secondary **Consultant**.
_Avoid_: Physicist, tech, user

**Ticket**:
One unit of work to be done, and the record of it being done, for a **Client** and **Facility**, assigned to a **Consultant** and billed through **Service Lines**.
_Avoid_: Work order, job, task

**Ticket Type**:
What kind of work a **Ticket** is: Asset Inspection, Shielding Plan, Area Survey or General.

**Inspection Type**:
The depth of an **Asset Inspection**: Full QC, Partial QC, Leakage Survey, or Full QC with Leakage Survey. A **Partial QC** covers a specific repair such as a tube or detector replacement.
_Avoid_: Test type

**Asset Inspection**:
A **Ticket** that tests one **Asset**. Its result updates the **Asset**'s last test date and **Inspection Due**.
_Avoid_: Test, QC visit

**Area Survey**:
A **Ticket** that measures radiation levels around one or more rooms rather than testing an **Asset**.

**Shielding Plan**:
A **Ticket** to design or assess the radiation shielding for a room, tracked through its own progress states.

**Ticket Status**:
Where a **Ticket** is in its life: Active, Invoiced, Closed or Canceled. Pending and Review are legacy statuses that are no longer part of the working vocabulary.

**Travel**:
Time a **Consultant** spends getting to a **Facility**, charged hourly, as a flat rate, or not at all. A trip covering several **Facilities** can be **Split Travel**.

## Billing

**Service**:
A kind of billable work with a standard price, such as an hourly consulting rate or an inspection of a given **Asset Type**.

**Rate**:
The price of one **Service** for a **Client**, **Facility** or **Asset Type**. A **Client**'s **Rate Sheet** sets the defaults.

**Rate Sheet**:
A named set of default **Rates** by **Ticket Type**, **Inspection Type** and **Asset Category**, assigned to **Clients**.

**Service Line**:
One priced line (service, quantity, rate, total) created from a **Ticket** and later placed on an **Invoice**.
_Avoid_: Line item, charge

**Invoice**:
A request for payment sent to a **Client** (or its **Bill To**) for one or more **Tickets**' **Service Lines**.
_Avoid_: Bill

**Invoice Status**:
Where an **Invoice** is: Active, Reviewed, Sent, Overdue, Paid, Canceled, or Credited/Zeroed.

**Bill To**:
The party an **Invoice** is addressed to when that differs from the **Client**, optionally limited to certain **Ticket Types**.
_Avoid_: Send to

**Billing Type**:
How a **Client**, **Facility** or **Asset** is charged: Billable, Per Facility, or one of two **Contract** forms that either cover or separately invoice repairs and replacements.

**Contract**:
A standing agreement with a **Client** or **Facility** that bills a fixed amount on a recurring schedule instead of per **Ticket**, with a start, end and renewal status.
_Avoid_: Agreement, subscription

**Standing PO**:
A purchase order number on a **Client** that applies to all its **Invoices** for a date range.

## Development billing

**Dev Time**:
Hours the developer spends building and maintaining MEL, recorded per work session and billed to the business owner separately from client work.
_Avoid_: Timekeeping, dev hours

**Hosting Fee**:
The monthly charge for running MEL, billed as a **Dev Time** line.
