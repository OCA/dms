# Copyright 2020 Creu Blanca
# Copyright 2017-2019 MuK IT GmbH
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    documents_binary_max_size = fields.Integer(
        string="Size",
        help="Defines the maximum upload size in MB. Default (25MB)",
        config_parameter="dms.binary_max_size",
        # This default value is used to display that data when accessing
        # Documents > Settings, even if the config_parameter has not been created.
        # It is also used as the default in _get_binary_max_size() method (dms.file)
        default=25,
    )

    documents_forbidden_extensions = fields.Char(
        string="Extensions",
        help="Defines a list of forbidden file extensions. (Example: 'exe,msi')",
        config_parameter="dms.forbidden_extensions",
    )
