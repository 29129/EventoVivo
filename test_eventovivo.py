import unittest
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from eventovivo import EventoVivo

class Reglas(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.e=EventoVivo(Path(self.tmp.name)/'prueba.db')
        self.s=self.e.publicar('Taller ficticio','Aula ficticia','2026-11-28T10:00','2026-11-28T11:00',1,'organizador')
    def tearDown(self): self.tmp.cleanup()
    def test_ultima_plaza_concurrente(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            r=list(pool.map(lambda u:self.e.inscribir(u,self.s),['P01','P02']))
        self.assertEqual(sorted(x['estado'] for x in r),['confirmada','espera'])
    def test_promocion_idempotente(self):
        a=self.e.inscribir('P01',self.s); b=self.e.inscribir('P02',self.s); c=self.e.inscribir('P03',self.s)
        self.assertEqual(self.e.cancelar(a['id'],'P01'),b['id'])
        self.assertIsNone(self.e.cancelar(a['id'],'P01'))
        self.assertEqual(self.e.mis_inscripciones('P03')[0]['estado'],'espera')
    def test_acceso_idempotente(self):
        a=self.e.inscribir('P01',self.s)
        self.assertEqual(self.e.acceso(a['codigo'],'organizador'),'registrado')
        self.assertEqual(self.e.acceso(a['codigo'],'organizador'),'ya registrado')
        self.assertEqual(self.e.panel('organizador')[0]['asistencia'],1)

    def test_acceso_repetido_no_bloquea_otro_codigo(self):
        sesion = self.e.publicar(
            'Taller con dos plazas', 'Aula ficticia',
            '2026-11-28T12:00', '2026-11-28T13:00', 2, 'organizador',
        )
        primera = self.e.inscribir('P01', sesion)
        segunda = self.e.inscribir('P02', sesion)
        self.assertEqual(self.e.acceso(primera['codigo'], 'organizador'), 'registrado')
        self.assertEqual(self.e.acceso(primera['codigo'], 'organizador'), 'ya registrado')
        self.assertEqual(self.e.acceso(segunda['codigo'], 'organizador'), 'registrado')
        panel = next(fila for fila in self.e.panel('organizador') if fila['id'] == sesion)
        self.assertEqual(panel['asistencia'], 2)

    def test_integracion_y_encuesta(self):
        a=self.e.inscribir('P01',self.s); b=self.e.inscribir('P02',self.s)
        self.assertIsNone(b['codigo'])
        self.e.cancelar(a['id'],'P01')
        c=self.e.mis_inscripciones('P02')[0]
        self.e.acceso(c['codigo'],'organizador'); self.e.valorar(c['id'],'P02',5)
        p=self.e.panel('organizador')[0]
        self.assertEqual((p['confirmados'],p['espera'],p['asistencia'],p['respuestas'],p['satisfaccion']),(1,0,1,1,5))
    def test_aforo_rechazado_conserva_datos(self):
        s=self.e.publicar('Otro','Lugar','2026-11-28T12:00','2026-11-28T13:00',2,'organizador')
        self.e.inscribir('P01',s); self.e.inscribir('P02',s)
        with self.assertRaises(ValueError): self.e.aforo(s,1,'organizador')
        self.assertEqual(self.e.panel('organizador')[1]['aforo'],2)
    def test_aforo_aceptado(self):
        s=self.e.publicar('Otro','Lugar','2026-11-28T12:00','2026-11-28T13:00',20,'organizador')
        self.e.aforo(s,15,'organizador')
        self.assertEqual(self.e.panel('organizador')[1]['aforo'],15)
    def test_choque_horario(self):
        s=self.e.publicar('Otro','Lugar','2026-11-28T10:30','2026-11-28T12:00',2,'organizador')
        self.e.inscribir('P01',self.s)
        with self.assertRaises(ValueError): self.e.inscribir('P01',s)
    def test_duplicado(self):
        self.e.inscribir('P01',self.s)
        with self.assertRaises(ValueError): self.e.inscribir('P01',self.s)
    def test_propiedad(self):
        a=self.e.inscribir('P01',self.s)
        with self.assertRaises(PermissionError): self.e.cancelar(a['id'],'P02')
    def test_roles(self):
        for accion in [lambda:self.e.panel('participante'),lambda:self.e.aforo(self.s,1,'participante'),lambda:self.e.acceso('x','participante')]:
            with self.assertRaises(PermissionError): accion()
    def test_codigos_invalidos(self):
        a=self.e.inscribir('P01',self.s); self.e.cancelar(a['id'],'P01')
        for code in [a['codigo'],'desconocido']:
            with self.assertRaises(ValueError): self.e.acceso(code,'organizador')
    def test_encuesta_sin_acceso_o_fuera_rango(self):
        a=self.e.inscribir('P01',self.s)
        for n in [0,6,4]:
            with self.assertRaises(ValueError): self.e.valorar(a['id'],'P01',n)
    def test_publicacion_invalida(self):
        with self.assertRaises(ValueError): self.e.publicar('','Lugar','2026-11-28T11:00','2026-11-28T10:00',0,'organizador')
    def test_estado_vacio(self):
        e=EventoVivo(Path(self.tmp.name)/'vacia.db')
        self.assertEqual(e.agenda(),[])
    def test_posicion_espera(self):
        self.e.inscribir('P01',self.s); self.e.inscribir('P02',self.s); self.e.inscribir('P03',self.s)
        self.assertEqual(self.e.mis_inscripciones('P03')[0]['posicion'],2)

if __name__=='__main__': unittest.main(verbosity=2)
