# Copyright 2024 Your Name/Company
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
from odoo import Command

class TestBaseCommentTemplate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.TestModel = cls.env['base.comment.template']

        cls.ir_model_partner = cls.env['ir.model'].search(
            [('model', '=', 'res.partner')], limit=1
        )
        cls.ir_model_user = cls.env['ir.model'].search(
            [('model', '=', 'res.users')], limit=1
        )

        cls.ir_model_partner.write({'is_comment_template': True})
        cls.ir_model_user.write({'is_comment_template': True})

        cls.template = cls.TestModel.create({
            'name': 'Test Template',
            'position': 'before_lines',
            'text': '<p>Hello World</p>',
            'models': 'res.partner',
            'engine': 'inline_template',
        })
        
        cls.rec_with_partner = cls.template

        cls.rec_with_user = cls.TestModel.create({
            'name': 'Secondary Template',
            'position': 'before_lines',
            'text': '<p>Sale</p>',
            'models': 'res.users',
            'engine': 'inline_template',
        })

    def test_compute_model_ids(self):
        self.template._compute_model_ids()
        self.assertIn(self.ir_model_partner, self.template.model_ids)
        self.assertEqual(len(self.template.model_ids), 1)

    def test_constrains_models_invalid(self):
        with self.assertRaises(ValidationError):
            self.template.write({'models': 'non.existent.model'})

    def test_display_name_compute(self):
        self.template._compute_model_ids()
        self.template._compute_display_name()
    
        expected_name = "Test Template (Top)" 
        self.assertEqual(self.template.display_name, expected_name)
        
        template_with_ctx = self.template.with_context(comment_template_model_display=True)
        template_with_ctx._compute_display_name() 
        
        model_name = self.ir_model_partner.name
        
        self.assertIn("Test Template", template_with_ctx.display_name)
        self.assertIn(model_name, template_with_ctx.display_name)

    def test_global_template_and_partner(self):
        partner = self.env['res.partner'].create({'name': 'Test Customer'})
        self.template.write({
            'partner_ids': [Command.link(partner.id)],
            'global_template': False
        })
        self.assertEqual(self.template.partner_ids[0].id, partner.id)

    def test_search_model_ids_match(self):
        domain = self.TestModel._search_model_ids("=", "res.partner")
        result = self.TestModel.search(domain)

        self.assertIn(self.rec_with_partner, result)
        self.assertNotIn(self.rec_with_user, result)

    def test_search_model_ids_no_match(self):
        domain = self.TestModel._search_model_ids("=", "non.existent.model")
        result = self.TestModel.search(domain)

        self.assertNotIn(self.rec_with_partner, result)
        self.assertNotIn(self.rec_with_user, result)