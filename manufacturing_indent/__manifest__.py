{
    'name': 'Manufacturing Indent',
    'version': '18.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Raise raw material indents from MRP orders to the warehouse team with manager approval.',
    'description': """
Manufacturing Indent
====================

When a manufacturing order is confirmed, the production team often needs raw
materials that are not yet available. This module lets them raise a formal
indent to the warehouse instead of asking informally.

Features
--------
* Create indents directly from a manufacturing order
* Add product, quantity and required date per indent line
* Automatic indent sequence numbering
* Warehouse manager approval before stock is issued
* Menu and list views for pending, approved and rejected indents
* Access rights separated between production and warehouse users
""",
    'author': 'Cybrosys Technologies',
    'company': 'Cybrosys Techno Solutions',
    'maintainer': 'Cybrosys Technologies',
    'website': 'https://www.cybrosys.com',
    'depends': ['stock', 'mrp'],
    'data': [
        'security/ir.model.access.csv',
        'views/mrp_production_views.xml',
        'views/manufacturing_indent_menu.xml',
        'views/stock_indent_menu.xml',
        'views/mrp_indent_sequence.xml',
    ],
    'images': [
        'static/description/main_screenshot.png',
        'static/description/assets/screenshots/manufacturing_indent-1.png',
        'static/description/assets/screenshots/manufacturing_indent-2.png',
        'static/description/assets/screenshots/manufacturing_indent-3.png',
        'static/description/assets/screenshots/manufacturing_indent-4.png',
        'static/description/assets/screenshots/manufacturing_indent-5.png',
    ],
    'price': 5.0,
    'currency': 'USD',
    'license': 'LGPL-3',
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
