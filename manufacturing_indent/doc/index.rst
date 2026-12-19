=========================
Manufacturing Indent
=========================

Raise a formal raw material indent from a manufacturing order to the warehouse
team, with manager approval and real stock transfers.

Overview
========

Production frequently needs components that are not yet available when an MO is
confirmed. Instead of asking the warehouse verbally, this module lets the
production user create an indent that the warehouse manager must approve before
stock is issued.

An indent can be linked to a manufacturing order (**Order For: Produce**) or
raised independently for other needs (**Order For: Other**).

Workflow
========

``Draft``
    The indent has been created and can still be edited.

``Waiting Approval``
    The production user has submitted the indent. Only a warehouse manager can
    act on it from here.

``In Progress``
    Approved. The product lines are confirmed and the approval date is stamped.

``Moves Created``
    Transfers have been generated from the source to the destination location.

``Done``
    The transfers are validated and the indent is closed.

``Rejected`` / ``Cancelled``
    Rejecting an indent also cancels the originating manufacturing order.

Configuration
=============

1. Install the module. It depends on ``Manufacturing`` and ``Inventory``.
2. Go to **Inventory > Configuration > Settings** and confirm the indent
   sequence under **Settings > Technical > Sequences**.
3. Make sure the users who must approve indents are members of the warehouse
   manager group.

Usage
=====

1. Open a confirmed manufacturing order.
2. Click **Create Indent**. The indent is pre-filled with the raw material moves
   and the planned start date of the MO.
3. Review the product lines: product, quantity, unit of measure, source and
   destination location, lead time and purpose.
4. Set the requirement level to **Ordinary** or **Urgent**.
5. Click **Confirm** to send it for approval.
6. As a warehouse manager, **Approve** the indent and then **Transfer** the
   stock. Availability is checked before the transfer is created.

Notes
=====

* Service products cannot be transferred; the module blocks them explicitly.
* If the available quantity in the source location is lower than the requested
  quantity, the transfer is refused with the available quantity in the message.

Support
=======

Cybrosys Technologies - https://www.cybrosys.com

Please include your Odoo version, the exact steps to reproduce and the full
traceback when reporting an issue.
