"""EventoVivo académico local. Solo datos ficticios. Python 3.10 o posterior."""
import sqlite3
from contextlib import contextmanager
import secrets
from datetime import datetime

class EventoVivo:
    def __init__(self, path='eventovivo.sqlite3'):
        self.path = str(path)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS sesiones(
                id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, lugar TEXT NOT NULL,
                inicio TEXT NOT NULL, fin TEXT NOT NULL, aforo INTEGER NOT NULL CHECK(aforo>0));
            CREATE TABLE IF NOT EXISTS inscripciones(
                id INTEGER PRIMARY KEY, usuario TEXT NOT NULL, sesion INTEGER NOT NULL REFERENCES sesiones(id),
                estado TEXT NOT NULL CHECK(estado IN ('confirmada','espera','cancelada')),
                codigo TEXT UNIQUE NOT NULL, UNIQUE(usuario,sesion));
            CREATE TABLE IF NOT EXISTS accesos(
                inscripcion INTEGER PRIMARY KEY REFERENCES inscripciones(id));
            CREATE TABLE IF NOT EXISTS valoraciones(
                inscripcion INTEGER PRIMARY KEY REFERENCES accesos(inscripcion), nota INTEGER CHECK(nota BETWEEN 1 AND 5));
            CREATE TABLE IF NOT EXISTS cambios(
                id INTEGER PRIMARY KEY, sesion INTEGER NOT NULL, anterior INTEGER, nuevo INTEGER, fecha TEXT);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def organizador(rol):
        if rol != 'organizador':
            raise PermissionError('Esta operación requiere el rol organizador')

    def publicar(self, titulo, lugar, inicio, fin, aforo, rol):
        self.organizador(rol)
        a,b = datetime.fromisoformat(inicio), datetime.fromisoformat(fin)
        if not titulo.strip() or not lugar.strip() or a >= b or isinstance(aforo,bool) or not isinstance(aforo,int) or aforo <= 0:
            raise ValueError('Revise título, lugar, fechas y aforo entero positivo')
        with self.connect() as db:
            return db.execute('INSERT INTO sesiones(titulo,lugar,inicio,fin,aforo) VALUES(?,?,?,?,?)',
                              (titulo.strip(),lugar.strip(),a.isoformat(),b.isoformat(),aforo)).lastrowid

    def agenda(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("""SELECT s.*, s.aforo-(SELECT COUNT(*) FROM inscripciones i
                WHERE i.sesion=s.id AND i.estado='confirmada') AS disponibles FROM sesiones s ORDER BY inicio,id""")]

    def conflicto(self, db, usuario, sesion):
        s = db.execute('SELECT * FROM sesiones WHERE id=?',(sesion,)).fetchone()
        return db.execute("""SELECT 1 FROM inscripciones i JOIN sesiones t ON t.id=i.sesion
            WHERE i.usuario=? AND i.estado='confirmada' AND t.id!=? AND t.inicio<? AND t.fin>?""",
            (usuario,sesion,s['fin'],s['inicio'])).fetchone() is not None

    def inscribir(self, usuario, sesion):
        if not usuario.strip():
            raise ValueError('Ingrese un identificador ficticio')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            s = db.execute('SELECT * FROM sesiones WHERE id=?',(sesion,)).fetchone()
            if s is None: raise ValueError('Sesión desconocida')
            if db.execute('SELECT 1 FROM inscripciones WHERE usuario=? AND sesion=?',(usuario,sesion)).fetchone():
                raise ValueError('Ya existe una solicitud para esa sesión; consulte su estado')
            if self.conflicto(db,usuario,sesion): raise ValueError('Choque de horario con otra inscripción confirmada')
            n = db.execute("SELECT COUNT(*) FROM inscripciones WHERE sesion=? AND estado='confirmada'",(sesion,)).fetchone()[0]
            estado = 'confirmada' if n < s['aforo'] else 'espera'
            codigo = secrets.token_hex(6)
            ident = db.execute('INSERT INTO inscripciones(usuario,sesion,estado,codigo) VALUES(?,?,?,?)',
                              (usuario,sesion,estado,codigo)).lastrowid
            return {'id':ident,'estado':estado,'codigo':codigo if estado=='confirmada' else None}

    def mis_inscripciones(self, usuario):
        with self.connect() as db:
            rows = db.execute("""SELECT i.*,s.titulo,s.inicio FROM inscripciones i JOIN sesiones s ON s.id=i.sesion
                WHERE usuario=? ORDER BY i.id""",(usuario,)).fetchall()
            result=[]
            for row in rows:
                r=dict(row)
                r['posicion']=None
                if r['estado']=='espera':
                    r['posicion']=db.execute("SELECT COUNT(*) FROM inscripciones WHERE sesion=? AND estado='espera' AND id<=?",(r['sesion'],r['id'])).fetchone()[0]
                if r['estado']!='confirmada': r['codigo']=None
                result.append(r)
            return result

    def cancelar(self, ident, usuario):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            i=db.execute('SELECT * FROM inscripciones WHERE id=?',(ident,)).fetchone()
            if not i or i['usuario']!=usuario: raise PermissionError('Solo puede cancelar su propia inscripción')
            if db.execute('SELECT 1 FROM accesos WHERE inscripcion=?',(ident,)).fetchone():
                raise ValueError('El acceso ya fue registrado; esta demo no cancela asistencias')
            if i['estado']=='cancelada': return None
            db.execute("UPDATE inscripciones SET estado='cancelada' WHERE id=?",(ident,))
            if i['estado']!='confirmada': return None
            for c in db.execute("SELECT * FROM inscripciones WHERE sesion=? AND estado='espera' ORDER BY id",(i['sesion'],)).fetchall():
                if not self.conflicto(db,c['usuario'],i['sesion']):
                    db.execute("UPDATE inscripciones SET estado='confirmada' WHERE id=?",(c['id'],))
                    return c['id']
            return None

    def acceso(self, codigo, rol):
        self.organizador(rol)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            i=db.execute('SELECT * FROM inscripciones WHERE codigo=?',(codigo,)).fetchone()
            if not i or i['estado']!='confirmada': raise ValueError('Código inválido o inscripción no confirmada')
            n=db.execute('INSERT OR IGNORE INTO accesos(inscripcion) VALUES(?)',(i['id'],)).rowcount
            return 'registrado' if n else 'ya registrado'

    def aforo(self, sesion, nuevo, rol):
        self.organizador(rol)
        if isinstance(nuevo,bool) or not isinstance(nuevo,int) or nuevo<=0: raise ValueError('Aforo entero positivo requerido')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            s=db.execute('SELECT * FROM sesiones WHERE id=?',(sesion,)).fetchone()
            if not s: raise ValueError('Sesión desconocida')
            if nuevo>s['aforo']: raise ValueError('CR01 solo permite reducir o conservar el aforo')
            n=db.execute("SELECT COUNT(*) FROM inscripciones WHERE sesion=? AND estado='confirmada'",(sesion,)).fetchone()[0]
            if nuevo<n: raise ValueError(f'Hay {n} confirmados; no se puede reducir por debajo de ese valor')
            db.execute('UPDATE sesiones SET aforo=? WHERE id=?',(nuevo,sesion))
            db.execute('INSERT INTO cambios(sesion,anterior,nuevo,fecha) VALUES(?,?,?,?)',(sesion,s['aforo'],nuevo,datetime.now().astimezone().isoformat()))

    def valorar(self, ident, usuario, nota):
        if isinstance(nota,bool) or not isinstance(nota,int) or not 1<=nota<=5: raise ValueError('La valoración debe estar entre 1 y 5')
        with self.connect() as db:
            i=db.execute('SELECT usuario FROM inscripciones WHERE id=?',(ident,)).fetchone()
            if not i or i['usuario']!=usuario: raise PermissionError('La inscripción no le pertenece')
            if not db.execute('SELECT 1 FROM accesos WHERE inscripcion=?',(ident,)).fetchone(): raise ValueError('Debe registrar acceso antes de valorar')
            db.execute('INSERT INTO valoraciones(inscripcion,nota) VALUES(?,?) ON CONFLICT(inscripcion) DO UPDATE SET nota=excluded.nota',(ident,nota))

    def panel(self, rol):
        self.organizador(rol)
        with self.connect() as db:
            return [dict(r) for r in db.execute("""SELECT s.id,s.titulo,s.aforo,
                (SELECT COUNT(*) FROM inscripciones i WHERE i.sesion=s.id AND i.estado='confirmada') confirmados,
                (SELECT COUNT(*) FROM inscripciones i WHERE i.sesion=s.id AND i.estado='espera') espera,
                (SELECT COUNT(*) FROM accesos a JOIN inscripciones i ON i.id=a.inscripcion WHERE i.sesion=s.id) asistencia,
                (SELECT COUNT(*) FROM valoraciones v JOIN inscripciones i ON i.id=v.inscripcion WHERE i.sesion=s.id) respuestas,
                (SELECT AVG(v.nota) FROM valoraciones v JOIN inscripciones i ON i.id=v.inscripcion WHERE i.sesion=s.id) satisfaccion
                FROM sesiones s ORDER BY s.id""")]
