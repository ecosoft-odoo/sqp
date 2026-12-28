# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2004-2009 Tiny SPRL (<http://tiny.be>).
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################

import netsvc
from osv import osv, fields
import decimal_precision as dp
from tools.translate import _

class res_partner(osv.osv):
    _inherit = "res.partner"
    
    def _get_search_key(self, cr, uid, ids, name, args, context=None):
        res = {}
        for parnter in self.browse(cr, uid, ids, context=context):
            res[parnter.id] = '%0*d' % (6, parnter.id)
        return res
    
    _columns = {
        'search_key': fields.function(_get_search_key, method=True, type='char', string='Search Key', store=True),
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
    
    def name_search(self, cr, uid, name, args=None, operator='ilike', context=None, limit=100):
        if not args:
            args = []
        if name and operator in ('=', 'ilike', '=ilike', 'like', '=like'):
            # search on the name of the contacts and of its company
            search_name = name
            if operator in ('ilike', 'like'):
                search_name = '%%%s%%' % name
            if operator in ('=ilike', '=like'):
                operator = operator[1:]
            # kittiu
            #query_args = {'name': search_name}
            query_args = {'name': search_name, 'search_key': search_name}
            # -- kittiu
            limit_str = ''
            if limit:
                limit_str = ' limit %(limit)s'
                query_args['limit'] = limit
            cr.execute('''SELECT partner.id FROM res_partner partner
                          LEFT JOIN res_partner company ON partner.parent_id = company.id
                          WHERE partner.search_key ''' + operator +''' %(search_key)s
                             OR partner.email ''' + operator +''' %(name)s
                             OR partner.name || ' (' || COALESCE(company.name,'') || ')'
                          ''' + operator + ' %(name)s ' + limit_str, query_args)
            ids = map(lambda x: x[0], cr.fetchall())
            ids = self.search(cr, uid, [('id', 'in', ids)] + args, limit=limit, context=context)
            if ids:
                return self.name_get(cr, uid, ids, context)
        return super(res_partner,self).name_search(cr, uid, name, args, operator=operator, context=context, limit=limit)

res_partner()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
