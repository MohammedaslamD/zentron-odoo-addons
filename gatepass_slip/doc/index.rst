=================
Gate Pass
=================

Issue a printable gate pass slip for outgoing deliveries, so the security desk
can verify the goods, the driver and the vehicle before anything leaves the
premises.

Overview
========

Gate pass slips are stored as their own records and linked to the stock picking
they belong to. Each slip carries the driver details, the vehicle details and a
reference from a configurable sequence, and can be printed as a PDF.

Configuration
=============

1. Install the module. It depends on ``Inventory`` only.
2. Go to **Inventory > Configuration > Settings** and check the gate pass
   sequence, or edit it under **Settings > Technical > Sequences**.
3. Grant the ``Gate Pass`` access rights to the users who should be able to
   create slips.

Usage
=====

1. Open an outgoing delivery order (**Inventory > Operations > Deliveries**).
2. Fill in the gate pass tab: driver name, phone number, vehicle number and
   vehicle type.
3. Save the delivery. A gate pass reference is generated automatically.
4. Print the gate pass report and hand it to the gatekeeper.

The gate pass list is available under **Inventory > Operations > Gate Pass**.

Support
=======

Cybrosys Technologies - https://www.cybrosys.com

Please include your Odoo version, the exact steps to reproduce and the full
traceback when reporting an issue.
