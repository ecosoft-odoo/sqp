# -*- coding: utf-8 -*-
from osv import osv, fields


class res_partner(osv.osv):
    _inherit = "res.partner"

    _columns = {
        'customer_create_date': fields.datetime('Create Date'),
        'revise_date': fields.datetime('Revise Date'),
    }

    _defaults = {
        'customer_create_date': fields.datetime.now,
    }

    def _auto_init(self, cr, context=None):
        cr.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'res_partner' "
            "AND column_name = 'customer_create_date'")
        column_exists = cr.fetchone()
        res = super(res_partner, self)._auto_init(cr, context=context)
        if not column_exists:
            cr.execute("UPDATE res_partner SET customer_create_date = create_date")
        return res

    def create(self, cr, uid, vals, context=None):
        partner_id = super(res_partner, self).create(cr, uid, vals, context=context)
        cr.execute(
            "UPDATE res_partner SET revise_date = %s WHERE id = %s",
            (vals.get('revise_date') or None, partner_id))
        return partner_id

    def write(self, cr, uid, ids, vals, context=None):
        system_fields = set([
            'last_reconciliation_date', 'signup_token', 'signup_type',
            'signup_expiration'])
        manual = 'revise_date' in vals
        if not manual and set(vals) - system_fields:
            vals = dict(vals, revise_date=fields.datetime.now())
        res = super(res_partner, self).write(cr, uid, ids, vals, context=context)
        if manual:
            partner_ids = [ids] if isinstance(ids, (int, long)) else list(ids)
            if partner_ids:
                cr.execute(
                    "UPDATE res_partner SET revise_date = %s WHERE id IN %s",
                    (vals['revise_date'] or None, tuple(partner_ids)))
        return res

    def copy_data(self, cr, uid, id, default=None, context=None):
        default = dict(default or {})
        default.setdefault('customer_create_date', fields.datetime.now())
        default.setdefault('revise_date', False)
        return super(res_partner, self).copy_data(
            cr, uid, id, default=default, context=context)


res_partner()
