# controllers/main.py
import json
from odoo import http
from odoo.http import request
from odoo import models, fields, api, _
import json
import re
from odoo import http
from odoo.http import request
from odoo import http
from odoo.http import request
import json
import logging
from datetime import date, time, datetime


_logger = logging.getLogger(__name__)

def _log(*args):
    """API trace messages -> Odoo log file (logger odoo.addons.battery_cell_api)."""
    _logger.info(' '.join(str(a) for a in args).strip())


def _clean_vals(Log, rec, api_name, log_rec=True):
    """Map incoming keys to model fields; tolerate whitespace/newlines and
    garbled keys from the machine (e.g. 'injection_cavity_pressure_ti\\n...\\nme'),
    and drop unknown keys instead of failing the whole request."""
    if log_rec:
        _log(api_name, "received:", rec)
    fields_ = {n: f for n, f in Log._fields.items()
               if n not in models.MAGIC_COLUMNS and n != 'display_name'}
    vals = {}
    for key, value in rec.items():
        name = re.sub(r'\s+', '', str(key))
        if name not in fields_ and name.lower() in fields_:
            name = name.lower()
        if name not in fields_:
            # garbled key: take the longest real field name it ends with
            match = max((f for f in fields_ if name.endswith(f)), key=len, default=None)
            if match:
                _logger.warning("%s: key %r mapped to %r", api_name, key, match)
                name = match
            else:
                _logger.warning("%s: ignored unknown key %r", api_name, key)
                continue
        if isinstance(value, str):
            value = value.strip()
        ftype = fields_[name].type
        if ftype in ('float', 'integer', 'monetary'):
            if value in ('', None):
                continue
            try:
                value = float(value) if ftype != 'integer' else int(float(value))
            except (TypeError, ValueError):
                # non-numeric text in a number field: keep the rest of the record
                _logger.warning("%s: field %r got non-numeric value %r, skipped", api_name, name, value)
                continue
        vals[name] = value
    return vals


class BatteryCellAPI(http.Controller):

    @http.route('/update_battery_cell', type='json', auth='public', methods=['POST'], csrf=False)
    def update_battery_cell(self, **kwargs):
        data = json.loads(request.httprequest.data)
        if data:
            battery_data_list = data.get('data', [])
            for battery_data in battery_data_list:
                request.env['battery.cell.log'].sudo().create(_clean_vals(request.env['battery.cell.log'].sudo(), battery_data, 'battery.cell.log'))
            return request
        else:
            _log("\n ---------------------Data Not Fount In BatteryCellAPI------------------------- \n")




class InjectionCellAPI(http.Controller):

    @http.route('/update_injection_cell', type='json', auth='public', methods=['POST'], csrf=False)
    def update_injection_cell(self, **kwargs):
        _log("\n======================= InjectionCellAPI Called =======================")

        raw_data = request.httprequest.data
        _log("Raw JSON Received:", raw_data)

        data = json.loads(raw_data)

        if data:
            injection_data_list = data.get('data', [])
            _log("Parsed Injection Data List:", injection_data_list)

            if injection_data_list:
                Log = request.env['injection.cell.log'].sudo()
                created = 0
                for injection_data in injection_data_list:
                    vals = _clean_vals(Log, injection_data, 'InjectionCellAPI')
                    _log("Creating Record:", vals)
                    Log.create(vals)
                    created += 1
                _log("All records successfully created.")
                return {'status': 'success', 'created': created}
            else:
                _log("'data' key is present but list is empty.")
        else:
            _log("No data found in request.")

# class CellClampBakingAPI(http.Controller):
#
#     @http.route(['/update_cell_clamp_baking', '/update_mes_formation'], type='json', auth='public', methods=['POST'], csrf=False)
#     def update_cell_clamp_baking(self, **kwargs):
#         _logger.warning("\n======================= CellClampBakingAPI Called =======================")
#
#         raw_data = request.httprequest.data
#         _logger.warning(f"Raw JSON Received: {raw_data}")
#
#         data = json.loads(raw_data)
#
#         _logger.warning(f"Raw JSON Received: {data}")
#         if data:
#             # Parse nested structure: CommandRequestJson → EquipmentInfo → data
#             command_request = data.get('CommandRequestJson', {})
#             equipment_info  = command_request.get('EquipmentInfo', [])
#
#             total_created = 0
#             for equipment in equipment_info:
#                 records = equipment.get('data', [])
#                 for record in records:
#                     _logger.warning("Creating Record:", record)
#                     request.env['cell.clamp.baking.log'].sudo().create(record)
#                     total_created += 1
#
#             _logger.warning(f"All records successfully created. Total: {total_created}")
#         else:
#             _logger.warning("No data found in request.")

class CellClampBakingAPI(http.Controller):

    @http.route(['/update_cell_clamp_baking'], type='json', auth='public', methods=['POST'],
                csrf=False)
    def update_cell_clamp_baking(self, **kwargs):
        # print("\n======================= CellClampBakingAPI Called ===================")
        raw_data = request.httprequest.data
        # print("Raw JSON Received:", raw_data)


        _logger.warning("\n======================= CellClampBakingAPI Called ===================")
        _logger.warning("Something seems off: %s", raw_data)  # warnings

        def success_response(message="Formation data received successfully"):
            return {
                "status": True,
                "Message": message,
                "Res_Time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000")
            }

        def failure_response(message="Invalid barcode or missing required field"):
            return {
                "status": False,
                "Message": message,
                "Res_Time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000")
            }

        try:
            data = json.loads(raw_data)
        except Exception as e:
            # print("JSON parse error:", e)
            _logger.warning("JSON parse error:", e)
            return failure_response("Invalid JSON")

        if not data:
            # print("No data found in request.")
            _logger.warning("No data found in request.")
            return failure_response("Empty request")

        # Handle both JSON-RPC wrapped and direct payloads
        if 'params' in data:
            payload = data['params']
        else:
            payload = data

        command_request = payload.get('CommandRequestJson', {})
        equipment_info = command_request.get('EquipmentInfo', {})

        # EquipmentInfo can be either a DICT or a LIST — handle both
        if isinstance(equipment_info, dict):
            all_record_lists = [equipment_info.get('data', [])]
        elif isinstance(equipment_info, list):
            all_record_lists = [e.get('data', []) for e in equipment_info if isinstance(e, dict)]
        else:
            # print(f"Unexpected EquipmentInfo type: {type(equipment_info)}")
            _logger.warning(f"Unexpected EquipmentInfo type: {type(equipment_info)}")
            return failure_response("Unexpected EquipmentInfo format")

        total_created = 0
        for records in all_record_lists:
            for record in records:
                if not isinstance(record, dict):
                    # print(f"Skipping non-dict record: {record}")
                    _logger.warning(f"Skipping non-dict record: {record}")
                    continue
                try:
                    # print("Creating Record:", record)
                    _logger.warning("Creating Record:", record)
                    request.env['cell.clamp.baking.log'].sudo().create(record)
                    total_created += 1
                except Exception as e:
                    # print(f"Failed to create record: {e}\nRecord: {record}")
                    _logger.warning(f"Failed to create record: {e}\nRecord: {record}")
                    return failure_response(f"Failed to save record: {str(e)}")

        _logger.warning(f"All records successfully created. Total: {total_created}")
        return request

    # @http.route(['/update_cell_clamp_baking', '/update_mes_formation'], type='http', auth='public', methods=['POST'], csrf=False)
    # def update_cell_clamp_baking(self, **kwargs):
    #     print("\n======================= CellClampBakingAPI Called ===========2222222222222============")
    #     print(type,"Type .......................")
    #     # 1. Grab raw bytes data from incoming request
    #     raw_bytes = request.httprequest.data
    #     if not raw_bytes:
    #         print("No data found in request.")
    #         return request.make_response(
    #             json.dumps({'status': 'error', 'message': 'Empty payload'}),
    #             headers=[('Content-Type', 'application/json')]
    #         )
    #
    #     # 2. Decode payload safely into string format
    #     raw_data = raw_bytes.decode('utf-8', errors='ignore').strip()
    #     print(f"Raw Data Received (Length): {len(raw_data)}")
    #
    #     # 3. FIX HARDWARE NUMBER FORMATS FIRST (e.g., ': 0. ,' -> ': 0.0,')
    #     raw_data = re.sub(r'([:,\[])\s*(-?\d+)\.\s*([,}\]\r\n])', r'\1 \2.0\3', raw_data)
    #
    #     # 4. FIX UNEXPECTED TRUNCATION BY EXTRACTING VALID COMPLETED SLOTS ONLY
    #     if not (raw_data.endswith('}]}}') or raw_data.endswith('}]]}}') or raw_data.endswith('}')):
    #         print("⚠️ Truncated payload detected from hardware. Reconstructing valid blocks using regex extraction...")
    #
    #         # Escape illegal raw machine backslashes inside fields so regex doesn't choke
    #         raw_data = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', raw_data)
    #
    #         # IMPROVED REGEX: Match non-greedily from {"equipment_code" up to a valid closing object brace
    #         # Ensure it strictly looks for a balanced properties group ending with a valid number/string/bool token closure
    #         valid_blocks = re.findall(r'(\{"equipment_code".*?\})', raw_data)
    #
    #         # Filter out any blocks that are themselves structurally truncated inside the regex catch
    #         sanitized_blocks = []
    #         for block in valid_blocks:
    #             # If the block was cut off mid-way through a property string (e.g., ends in the middle of a key name/value), drop it
    #             if block.count('{') == block.count('}') and not block.endswith(':"}') and not block.endswith(',}'):
    #                 sanitized_blocks.append(block)
    #
    #         if sanitized_blocks:
    #             print(f"♻️ Isolated {len(sanitized_blocks)} complete records. Discarding broken trailing fragment.")
    #             # Forcefully assemble a beautifully formed, syntactically perfect JSON tree structure
    #             clean_string = (
    #                     '{"CommandID": "update_mes_formation_repaired", '
    #                     '"CommandRequestJson": {"EquipmentInfo": [{"data": [' +
    #                     ','.join(sanitized_blocks) +
    #                     ']}]}}'
    #             )
    #         else:
    #             print("❌ Payload was cut off so early that no single object block survived validation.")
    #             return request.make_response(
    #                 json.dumps({'status': 'error',
    #                             'message': 'Payload critically corrupted prior to identifiable block arrays.'}),
    #                 headers=[('Content-Type', 'application/json')]
    #             )
    #     else:
    #         print("📦 Payload structural format naturally intact. Running standard text cleanup.")
    #         # Standard cleanup for intact payloads
    #         raw_data = re.sub(r',\s*(?=[\]}])', '', raw_data)
    #         clean_string = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', raw_data)
    #
    #     # 5. Attempt JSON parsing
    #     try:
    #         data = json.loads(clean_string)
    #     except Exception as e:
    #         print(f"❌ JSON Parsing critically failed: {str(e)}")
    #         error_char = getattr(e, 'pos', len(clean_string) - 50)
    #         snippet_start = max(0, error_char - 50)
    #         snippet_end = min(len(clean_string), error_char + 50)
    #         print("Error context snippet around failure:", clean_string[snippet_start:snippet_end])
    #
    #         return request.make_response(
    #             json.dumps({'status': 'error', 'message': f'Malformed JSON formatting string: {str(e)}'}),
    #             headers=[('Content-Type', 'application/json')]
    #         )
    #
    #     # 6. Loop data and create Odoo database records
    #     total_created = 0
    #     if data:
    #         command_request = data.get('CommandRequestJson', {})
    #         equipment_info = command_request.get('EquipmentInfo', {})
    #
    #         if isinstance(equipment_info, dict):
    #             equipment_list = [equipment_info]
    #         elif isinstance(equipment_info, list):
    #             equipment_list = equipment_info
    #         else:
    #             equipment_list = []
    #
    #         for equipment in equipment_list:
    #             records = equipment.get('data', [])
    #             for record in records:
    #                 # Scrub jig_num key
    #                 record.pop('jig_num', None)
    #
    #                 try:
    #                     # Direct database save loop
    #                     request.env['cell.clamp.baking.log'].sudo().create(record)
    #                     total_created += 1
    #                 except Exception as creation_error:
    #                     _logger.warning(f"Failed to create log entry row: {str(creation_error)}")
    #
    #         print(f"✅ Success! Data isolated and scrubbed. Total records added: {total_created}")
    #         return request.make_response(
    #             json.dumps({'status': 'success', 'created': total_created}),
    #             headers=[('Content-Type', 'application/json')]
    #         )
    #     else:
    #         print("❌ Processing aborted: Parsed data object mapping was empty.")
    #         return request.make_response(
    #             json.dumps({'status': 'error', 'message': 'No structured object context body found'}),
    #             headers=[('Content-Type', 'application/json')]
    #         )


class DegasMachineAPI(http.Controller):

    @http.route('/update_degas_machine', type='json', auth='public', methods=['POST'], csrf=False)
    def update_degas_machine(self, **kwargs):
        _log("\n======================= DegasMachineAPI Called =======================")
        data = json.loads(request.httprequest.data)
        if data:
            records = data.get('data', [])
            for rec in records:
                request.env['degas.machine.log'].sudo().create(_clean_vals(request.env['degas.machine.log'].sudo(), rec, 'degas.machine.log'))
            _log("All degas records created.")
        else:
            _log("No data found in request.")


class AssemblyMachineAPI(http.Controller):

    @http.route('/update_assembly_machine', type='json', auth='public', methods=['POST'], csrf=False)
    def update_assembly_machine(self, **kwargs):
        _log("\n======================= AssemblyMachineAPI Called =======================")
        data = json.loads(request.httprequest.data)
        if data:
            Log = request.env['assembly.machine.log'].sudo()
            valid = set(Log._fields)
            records = data if isinstance(data, list) else data.get('data', [])
            created = skipped = 0
            for rec in records:
                _log("assembly.machine.log received:", rec)
                vals = {k: v for k, v in rec.items() if k in valid and v not in (None, '')}
                unknown = set(rec) - valid
                if unknown:
                    _logger.warning("AssemblyMachineAPI: ignored unknown keys %s", sorted(unknown))
                # machine re-sends the same cell; skip exact duplicates
                if vals.get('battery_serial_number') and Log.search_count([
                        ('battery_serial_number', '=', vals['battery_serial_number']),
                        ('packaging_end_time', '=', vals.get('packaging_end_time') or False)]):
                    skipped += 1
                    continue
                Log.create(vals)
                created += 1
            _log(f"Assembly records created: {created}, duplicates skipped: {skipped}")
            return {'status': 'success', 'created': created, 'skipped': skipped}
        else:
            _log("No data found in request.")



class OCVMachineAPI(http.Controller):

    @http.route('/update_ocv_machine', type='json', auth='public', methods=['POST'], csrf=False)
    def update_ocv_machine(self, **kwargs):
        _log("\n======================= OCVMachineAPI Called =======================")
        data = json.loads(request.httprequest.data)
        if data:
            records = data.get('data', [])
            for rec in records:
                request.env['ocv.machine.log'].sudo().create(_clean_vals(request.env['ocv.machine.log'].sudo(), rec, 'ocv.machine.log'))
            _log("All OCV records created.")
        else:
            _log("No data found in request.")


class SlittingMachineAPI(http.Controller):

    @http.route('/update_slitting_machine', type='json', auth='public', methods=['POST'], csrf=False)
    def update_slitting_machine(self, **kwargs):
        _log("\n======================= SlittingMachineAPI Called =======================")
        raw_data = request.httprequest.data
        _log("Raw JSON Received:", raw_data)
        data = json.loads(raw_data)
        if data:
            records = data.get('data', [])
            for rec in records:
                _log("Creating Record:", rec)
                request.env['slitting.machine.log'].sudo().create(_clean_vals(request.env['slitting.machine.log'].sudo(), rec, 'slitting.machine.log'))
            _log("All slitting records created.")
        else:
            _log("No data found in request.")


class DryingOvenAPI(http.Controller):

    @http.route('/update_drying_oven', type='json', auth='public', methods=['POST'], csrf=False)
    def update_drying_oven(self, **kwargs):
        _log("\n======================= DryingOvenAPI Called =======================")
        raw_data = request.httprequest.data
        _log("Raw JSON Received:", raw_data)
        data = json.loads(raw_data)
        if data:
            if isinstance(data, list):
                records = data
            else:
                payload = data.get('params', data)
                payload = payload.get('CommandRequestJson', payload)
                records = payload.get('data', [])
            for rec in records:
                _log("Creating Record:", rec)
                request.env['drying.oven.log'].sudo().create(_clean_vals(request.env['drying.oven.log'].sudo(), rec, 'drying.oven.log'))
            _log(f"All drying oven records created. Total: {len(records)}")
            return {
                "status": True,
                "Message": f"Drying oven data received successfully. Total: {len(records)}",
                "Res_Time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000"),
            }
        _log("No data found in request.")
        return {
            "status": False,
            "Message": "Empty request",
            "Res_Time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000"),
        }


class WindingMachineAPI(http.Controller):

    @http.route('/update_winding_machine', type='json', auth='public', methods=['POST'], csrf=False)
    def update_winding_machine(self, **kwargs):
        _log("\n======================= WindingMachineAPI Called =======================")
        raw_data = request.httprequest.data
        _log("Raw JSON Received:", raw_data)
        data = json.loads(raw_data)
        if data:
            records = data.get('data', [])
            for rec in records:
                _log("Creating Record:", rec)
                request.env['winding.machine.log'].sudo().create(_clean_vals(request.env['winding.machine.log'].sudo(), rec, 'winding.machine.log'))
            _log("All winding machine records created.")
        else:
            _log("No data found in request.")


class OCVMESLogAPI(http.Controller):

    @http.route('/update_ocv_mes', type='json', auth='public', methods=['POST'], csrf=False)
    def update_ocv_mes(self, **kwargs):
        _log("\n======================= OCVMESLogAPI Called =======================")
        raw_data = request.httprequest.data
        _log("Raw JSON Received:", raw_data)
        data = json.loads(raw_data)
        if data:
            if isinstance(data, list):
                records = data
            else:
                payload = data.get('params', data)
                payload = payload.get('CommandRequestJson', payload)
                records = payload.get('data', [])
            for rec in records:
                # Flatten TestData array (ItemCode/Value pairs) into top-level fields
                test_data_map = {
                    item['ItemCode'].upper(): item['Value']
                    for item in rec.get('TestData', [])
                    if 'ItemCode' in item and 'Value' in item
                }
                flat_rec = {
                    'machine_id'    : rec.get('MachineId', ''),
                    'group_code'    : rec.get('GroupCode', ''),
                    'test_result'   : rec.get('TestResult', ''),
                    'timestamp'     : rec.get('TimeStamp', ''),
                    'product_sn'    : rec.get('ProductSn', ''),
                    'operator_id'   : rec.get('OperatorId', ''),
                    'sn_type'       : rec.get('SnType', ''),
                    'ng_code'       : rec.get('NgCode', ''),
                    'pallet'        : test_data_map.get('PALLET', ''),
                    'card'          : test_data_map.get('CARD', ''),
                    'voltage'       : test_data_map.get('VOLTAGE', ''),
                    'actual_voltage': test_data_map.get('ACTUALVOLTAGE', ''),
                    'resistance'    : test_data_map.get('RESISTANCE', ''),
                    'k_value'       : test_data_map.get('K_VALUE', ''),
                    'temperature'   : test_data_map.get('TEMPERATURE', ''),
                    'end_date_time' : test_data_map.get('END_DATE_TIME', ''),
                    'test_date'     : test_data_map.get('TEST_DATE', ''),
                }
                _log("Creating OCV MES Record:", flat_rec)
                request.env['ocv.mes.log'].sudo().create(flat_rec)
            _log(f"All OCV MES records created. Total: {len(records)}")
            return {
                "status": True,
                "Message": f"OCV data received successfully. Total: {len(records)}",
                "Res_Time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000"),
            }
        _log("No data found in request.")
        return {
            "status": False,
            "Message": "Empty request",
            "Res_Time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000"),
        }


class MesFormationAPI(http.Controller):

    @http.route('/update_mes_formation', type='json', auth='public', methods=['POST'], csrf=False)
    def update_mes_formation(self, **kwargs):
        _log("======================= MesFormationAPI Called =======================")
        raw = request.httprequest.data or b''
        try:
            data = json.loads(raw or b'{}')
        except Exception as e:
            _logger.warning("mes.formation.log: invalid JSON (%s): %r", e, raw[:500])
            return {'status': False, 'created': 0, 'message': 'Invalid JSON'}
        txt = str(data)
        _log("mes.formation.log received (%d chars):" % len(txt),
             txt if len(txt) <= 3000 else txt[:1500] + ' ... ' + txt[-800:])

        # The machine sends {"CommandRequestJson": {..., "data": [...]}, "CommandID": ...}
        # (possibly inside JSON-RPC "params" / "EquipmentInfo"). Find the first "data"
        # list anywhere in the payload; a bare record dict is accepted as one record.
        def _find_records(node, depth=0):
            if depth > 6:
                return None
            if isinstance(node, dict):
                if isinstance(node.get('data'), list):
                    return node['data']
                for v in node.values():
                    if isinstance(v, (dict, list)):
                        found = _find_records(v, depth + 1)
                        if found is not None:
                            return found
            elif isinstance(node, list):
                if node and all(isinstance(x, dict) and 'data' not in x for x in node):
                    return node
                out = []
                for x in node:
                    found = _find_records(x, depth + 1)
                    if found:
                        out.extend(found)
                return out or None
            return None

        records = _find_records(data)
        if records is None:
            records = [data] if isinstance(data, dict) and data else []
        _log(f"mes.formation.log: {len(records)} record(s) found in payload")

        Log = request.env['mes.formation.log'].sudo()
        created = failed = 0
        for rec in records:
            if not isinstance(rec, dict):
                _logger.warning("mes.formation.log: skipped non-record item %r", rec)
                failed += 1
                continue
            vals = _clean_vals(Log, rec, 'mes.formation.log', log_rec=False)
            if not vals:
                _logger.warning("mes.formation.log: no known fields in record %r", rec)
                failed += 1
                continue
            try:
                with request.env.cr.savepoint():
                    Log.create(vals)
                created += 1
            except Exception as e:
                _logger.warning("mes.formation.log: create failed (%s) for %r", e, vals)
                failed += 1

        _log(f"MES Formation records created: {created}, failed: {failed}")
        if not created:
            return {'status': False, 'created': 0, 'failed': failed,
                    'message': 'No records saved - check payload format / field names (see server log)'}
        return {'status': 'success', 'created': created, 'failed': failed}
