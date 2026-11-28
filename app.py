"""Prototipo navegable local de EventoVivo. Roles de demostración, sin autenticación."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path
from eventovivo import EventoVivo

e=EventoVivo(Path(__file__).with_name('demo.sqlite3'))
root=tk.Tk(); root.title('EventoVivo | Demostración académica'); root.geometry('1100x700')
root.configure(background='#f1f5f9')
style=ttk.Style(); style.theme_use('clam'); style.configure('.',font=('Segoe UI',11))
style.configure('TButton',padding=9); style.configure('Treeview',rowheight=34)
ttk.Label(root,text='EventoVivo',font=('Segoe UI',25,'bold')).pack(anchor='w',padx=24,pady=(20,4))
ttk.Label(root,text='Agenda universitaria · Datos ficticios · Roles de demostración sin autenticación').pack(anchor='w',padx=24)
bar=ttk.Frame(root);bar.pack(fill='x',padx=24,pady=12)
ttk.Label(bar,text='Identificador ficticio').pack(side='left'); user=tk.StringVar(value='P01')
ttk.Entry(bar,textvariable=user,width=12).pack(side='left',padx=8)
ttk.Label(bar,text='Rol de demostración').pack(side='left'); rol=tk.StringVar(value='participante')
ttk.Combobox(bar,textvariable=rol,values=['participante','organizador'],state='readonly',width=15).pack(side='left',padx=8)
status=tk.StringVar(value='Elija una sesión. Una lista de espera no confirma una plaza.')
ttk.Label(root,textvariable=status,wraplength=1020).pack(anchor='w',padx=24,pady=8)
tabs=ttk.Notebook(root);tabs.pack(expand=True,fill='both',padx=24,pady=12)
def tabla(nombre,cols):
    frame=ttk.Frame(tabs); tabs.add(frame,text=nombre)
    tree=ttk.Treeview(frame,columns=cols,show='headings',height=8)
    for c in cols:tree.heading(c,text=c);tree.column(c,width=115,minwidth=65)
    tree.pack(fill='both',expand=True,padx=8,pady=8)
    return frame,tree
fa,agenda=tabla('Agenda',['ID','Sesión','Lugar','Inicio','Fin','Disponibles'])
fm,mis=tabla('Mis inscripciones',['ID','Sesión','Estado','Posición','Credencial'])
fp,panel=tabla('Organización',['ID','Sesión','Aforo','Confirmados','Espera','Asistencia','Respuestas','Media'])
def selected(tree):
    if not tree.selection():raise ValueError('Seleccione una fila con el ratón o las flechas del teclado')
    return int(tree.item(tree.selection()[0])['values'][0])
def refresh():
    for tree in [agenda,mis,panel]:
        for i in tree.get_children():tree.delete(i)
    for s in e.agenda():agenda.insert('', 'end',values=[s[k] for k in ['id','titulo','lugar','inicio','fin','disponibles']])
    for i in e.mis_inscripciones(user.get()):mis.insert('','end',values=[i['id'],i['titulo'],i['estado'],i['posicion'] or '—',i['codigo'] or 'Sin credencial'])
    if rol.get()=='organizador':
        for p in e.panel(rol.get()):panel.insert('','end',values=[p[k] if p[k] is not None else 'Sin respuestas' for k in ['id','titulo','aforo','confirmados','espera','asistencia','respuestas','satisfaccion']])
    if not e.agenda():status.set('No hay sesiones publicadas. El organizador puede crear una sesión o cargar datos ficticios.')
def run(fn):
    status.set('Procesando solicitud…'); root.update_idletasks()
    try:
        msg=fn();refresh();status.set(str(msg) if msg is not None else 'Operación completada. Revise el estado actualizado.')
    except (ValueError,PermissionError,Exception) as ex:
        status.set(str(ex)); messagebox.showerror('Revise la solicitud',str(ex))
def signup():
    r=e.inscribir(user.get(),selected(agenda))
    return 'Plaza confirmada. Consulte su credencial en Mis inscripciones.' if r['estado']=='confirmada' else 'Está en lista de espera. Todavía no tiene plaza ni credencial.'
def rate():
    ident=selected(mis); n=simpledialog.askinteger('Encuesta breve','¿Cómo valora la sesión? 1 muy insatisfecho a 5 muy satisfecho.',minvalue=1,maxvalue=5)
    if n is not None:e.valorar(ident,user.get(),n);return 'Valoración guardada.'
def access():
    code=simpledialog.askstring('Validar acceso','Código de la credencial:')
    if code:return e.acceso(code.strip(),rol.get())
def reduce():
    ident=selected(panel);n=simpledialog.askinteger('Reducir aforo','Nuevo aforo entero positivo:',minvalue=1)
    if n is not None:e.aforo(ident,n,rol.get());return 'Aforo actualizado sin cancelar inscripciones.'
def publicar():
    e.organizador(rol.get())
    win=tk.Toplevel(root);win.title('Publicar sesión')
    fields={}
    for k,v in [('Título',''),('Lugar',''),('Inicio','2026-11-28T10:00'),('Fin','2026-11-28T11:00'),('Aforo','2')]:
        ttk.Label(win,text=k).pack(anchor='w',padx=15); fields[k]=ttk.Entry(win,width=40);fields[k].insert(0,v);fields[k].pack(padx=15,pady=5)
    def save():
        e.publicar(fields['Título'].get(),fields['Lugar'].get(),fields['Inicio'].get(),fields['Fin'].get(),int(fields['Aforo'].get()),rol.get());win.destroy();return 'Sesión publicada.'
    ttk.Button(win,text='Guardar sesión',command=lambda:run(save)).pack(pady=12)
def seed():
    e.organizador(rol.get())
    if e.agenda():raise ValueError('Ya hay sesiones. Publique otra sesión desde el formulario.')
    e.publicar('Taller ficticio de prototipado','Aula ficticia A','2026-11-28T10:00','2026-11-28T11:00',2,rol.get())
    e.publicar('Encuentro ficticio de software','Aula ficticia B','2026-11-28T10:30','2026-11-28T12:00',1,rol.get())
    return 'Datos ficticios cargados.'
for frame,label,fn in [(fa,'Solicitar plaza o entrar en espera',signup),(fm,'Cancelar mi inscripción',lambda:e.cancelar(selected(mis),user.get())),(fm,'Responder encuesta',rate),(fp,'Publicar sesión',publicar),(fp,'Reducir aforo',reduce),(fp,'Validar código de acceso',access),(fp,'Cargar datos ficticios',seed)]:
    ttk.Button(frame,text=label,command=lambda fn=fn:run(fn)).pack(side='left',padx=6,pady=10)
ttk.Button(bar,text='Actualizar datos',command=lambda:run(lambda:None)).pack(side='left',padx=10)
rol.trace_add('write',lambda *_:refresh())
refresh(); root.mainloop()
