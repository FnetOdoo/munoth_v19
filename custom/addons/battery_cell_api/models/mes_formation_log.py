from odoo import models, fields


class MesFormationLog(models.Model):
    _name = 'mes.formation.log'
    _description = 'MES Formation Log'
    _order = 'id desc'
    _rec_name = 'barcode'

    # Session
    equipment_code = fields.Char(string="Equipment Code")  # Sample: RYHC002, FORM-01

    # Cell info
    slot_id = fields.Integer(string="Slot ID")  # Sample: 1
    barcode = fields.Char(string="Barcode", index=True)  # Sample: M22051226A01$0000439

    # Step info
    step_no = fields.Integer(string="Step No")  # Sample: 1
    step_status = fields.Char(string="Step Status")  # Sample: STOP, SLEEP
    step_time = fields.Char(string="Step Time")  # Sample: 0
    start_time = fields.Char(string="Start Time")  # Sample: 1899-12-30 00:00:00
    end_time = fields.Char(string="End Time")  # Sample: 1899-12-30 00:00:00
    alarm = fields.Char(string="Alarm")

    # Electrical
    end_voltage = fields.Float(string="End Voltage")
    end_current = fields.Float(string="End Current")
    end_capacity = fields.Float(string="End Capacity")
    end_energy = fields.Float(string="End Energy")
