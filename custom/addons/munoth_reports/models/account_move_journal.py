from odoo import models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _get_valid_journal_types(self):
        # Odoo 19 only allows Miscellaneous journals on manual journal entries and silently
        # switches a Bank/Cash journal to Miscellaneous Operations on save.
        # Munoth (as in Odoo 15) also books manual entries directly in Bank/Cash journals.
        types = super()._get_valid_journal_types()
        if self.move_type == 'entry' and types == ['general']:
            types = ['general', 'bank', 'cash', 'credit']
        return types

    def _get_suitable_journal_ids(self, move_type, company=False):
        # Let the Journal dropdown of a manual entry also offer Bank/Cash journals.
        journals = super()._get_suitable_journal_ids(move_type, company)
        if move_type == 'entry':
            journals |= self.env['account.journal'].search([
                *self.env['account.journal']._check_company_domain(company or self.env.company),
                ('type', 'in', ('bank', 'cash', 'credit')),
            ])
        return journals
