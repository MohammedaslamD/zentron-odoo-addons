==================
Quality Assurance
==================

Define the quality checks a product must pass, and record the result on the
receipt or delivery where it happened.

Overview
========

The module is built on three objects:

``quality.measure``
    A reusable test definition, attached to a product and to the operation types
    that should trigger it. A measure is either **Quantitative** (with a minimum
    and maximum tolerated value) or **Qualitative** (pass / fail only).

``quality.alert``
    One quality event, linked to a stock picking and to a product. It collects
    the tests generated from the matching measures and computes an overall
    status.

``quality.test``
    An individual result inside an alert.

Overall status
==============

The alert status is computed and stored:

* ``Waiting`` - no test has been recorded yet.
* ``Passed`` - every test passed.
* ``Failed`` - at least one test failed.

Configuration
=============

1. Install the module. It depends on ``Inventory`` and ``Purchase``.
2. Go to **Quality > Configuration > Measures** and create a measure.
3. Select the product, the test type and, for quantitative tests, the minimum
   and maximum values.
4. Add the operation types that should trigger the measure in **Trigger On**.

Usage
=====

1. Process a receipt or a delivery of a product that has a matching measure.
2. Create the quality alert from the picking.
3. Click **Generate Tests** to pull in the measures configured for that product
   and operation type.
4. Record each result. The alert status updates automatically.
5. For a failure, fill in the root cause, the work centre and the responsible
   person so the rejection is traceable.

Security
========

Quality users are managed through a dedicated security group, separate from the
standard inventory groups. Assign it under **Settings > Users**.

Support
=======

Cybrosys Technologies - https://www.cybrosys.com

Please include your Odoo version, the exact steps to reproduce and the full
traceback when reporting an issue.
