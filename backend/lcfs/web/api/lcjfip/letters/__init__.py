"""
LCJFIP letters (#5284, #5285, #5286).

One generation path serves the three letters: the Incentive Award Letter and
the Cash and Credit Incentive Disbursement Letters. Each letter is a
definition (content.py) and a template that extends templates/letter.html.j2.
An analyst previews a letter, with every unresolved field marked, then issues
it; an issued letter keeps a snapshot of its values and renders to PDF.
"""
