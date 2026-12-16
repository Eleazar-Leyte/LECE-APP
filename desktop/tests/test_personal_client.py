import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import requests
from openpyxl import load_workbook
from desktop.modules.A_P_Operativo.personal_client import PersonalClient, validate_record, read_excel, write_excel
from desktop.modules.login.auth_client import AuthError, SessionInvalidError

CAT = {'areas':{1:'Oaxaca'},'puestos':{2:'Ayudante técnico'},'copes':{1:['CT PEC']}}
RAW = dict(apellido_paterno='Prueba',apellido_materno='Ficticio',nombre='Persona',nss='00123456789',rfc='RFC-FICTICIO',id_puesto=2,id_area=1,cope='CT PEC')
CTX = dict(api_base_url='http://127.0.0.1:8000',access_token='token-ficticio',empresa_id=1)

def resp(payload, status=200):
    r=Mock(status_code=status); r.json.return_value=payload; return r

class PersonalClientTests(unittest.TestCase):
    def setUp(self):
        self.send=Mock(); self.client=PersonalClient(CTX,self.send)

    def test_required_nss_and_rfc(self):
        for field in ('nss','rfc','apellido_materno'):
            with self.subTest(field=field), self.assertRaises(ValueError): validate_record(dict(RAW,**{field:'  '}),CAT)

    def test_zeros_and_optional_fields(self):
        record=validate_record(RAW,CAT)
        self.assertEqual(record['nss'],'00123456789'); self.assertIsNone(record['direccion']); self.assertEqual(record['id_puesto'],2)
        self.assertNotIn('empresa_id',record)

    def test_catalog_restrictions(self):
        for update in ({'id_puesto':1},{'id_area':2},{'cope':'CT TEH'},{'id_area':True}):
            with self.subTest(update=update),self.assertRaises(ValueError): validate_record(dict(RAW,**update),CAT)

    def test_company_scoped_catalogs(self):
        self.send.side_effect=[resp([{'id':1,'nombre':'Oaxaca'}]),resp([{'id':2,'nombre':'Ayudante técnico'}]),resp([{'cope':'CT PEC'}])]
        self.assertEqual(self.client.catalogs(),CAT)
        self.assertEqual(self.send.call_args_list[1].kwargs['params'],{'tipo':'Operativo'})
        for call in self.send.call_args_list:
            self.assertFalse(call.kwargs['allow_redirects'])
            self.assertEqual(requests.Request('GET',call.args[1],auth=call.kwargs['auth']).prepare().headers['Authorization'],'Bearer token-ficticio')

    def test_records_scope_and_empty(self):
        self.send.return_value=resp([]); self.assertEqual(self.client.records(1,'CT PEC',True),[])
        self.assertEqual(self.send.call_args.kwargs['params'],dict(area_id=1,cope='CT PEC',incluir_inactivos=True))
        self.send.return_value=resp([dict(RAW,empresa_id=2)])
        with self.assertRaises(AuthError): self.client.records(1,'CT PEC')

    def test_write_routes(self):
        self.send.return_value=resp({})
        data=validate_record(RAW,CAT); self.client.save(data); self.assertEqual(self.send.call_args.args,('POST',CTX['api_base_url']+'/personal/'))
        self.client.save(data,9); self.assertEqual(self.send.call_args.args,('PUT',CTX['api_base_url']+'/personal/operativo/9'))
        self.client.set_status(9,False); self.assertEqual(self.send.call_args.args,('PATCH',CTX['api_base_url']+'/personal/operativo/9/estado')); self.assertEqual(self.send.call_args.kwargs['json'],{'estado':False})

    def test_auth_and_safe_errors(self):
        self.send.return_value=resp({'detail':'dato-sensible-ficticio'},401)
        with self.assertRaises(SessionInvalidError): self.client.records(1,'CT PEC')
        self.send.return_value=resp({'detail':'dato-sensible-ficticio'},409)
        with self.assertRaises(AuthError) as error: self.client.save(RAW)
        self.assertNotIn('dato-sensible-ficticio',str(error.exception))

    def test_403_preserves_valid_session(self):
        self.send.return_value=resp({},403)
        with patch('desktop.modules.A_P_Operativo.personal_client.AuthClient.verify_session',return_value=CTX):
            with self.assertRaises(AuthError) as error: self.client.records(1,'CT PEC')
        self.assertNotIsInstance(error.exception,SessionInvalidError)

    def test_excel_roundtrip_and_formula_text(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'personal.xlsx'; write_excel(path,[dict(RAW,direccion='=texto-ficticio',id=1,estado=True)])
            rows=read_excel(path,CAT); self.assertEqual(rows[0]['nss'],RAW['nss']); self.assertEqual(rows[0]['direccion'],'=texto-ficticio')
            book=load_workbook(path); sheet=book.active; columns={c.value:c.column for c in sheet[1]}
            sheet.cell(2,columns['N.S.S.']).value=123456789; book.save(path); book.close()
            with self.assertRaisesRegex(ValueError,'Fila 2.*N.S.S.'): read_excel(path,CAT)

    def test_template_and_formula_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'plantilla.xlsx'; write_excel(path,[],True)
            with self.assertRaisesRegex(ValueError,'no contiene registros'): read_excel(path,CAT)
            write_excel(path,[RAW]); book=load_workbook(path); sheet=book.active; col=next(c.column for c in sheet[1] if c.value=='R.F.C.'); sheet.cell(2,col).value='=1+1'; book.save(path); book.close()
            with self.assertRaisesRegex(ValueError,'fórmulas'): read_excel(path,CAT)

if __name__=='__main__': unittest.main()
