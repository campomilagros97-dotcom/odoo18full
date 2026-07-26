products = env['product.product'].search([('multicurrency_display', '!=', False)], limit=5)
for p in products:
    print(f"Product: {p.name} | Display: {p.multicurrency_display}")
