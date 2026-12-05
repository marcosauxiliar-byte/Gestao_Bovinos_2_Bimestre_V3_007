from datetime import date, datetime, timezone, timedelta
def today(): return datetime.now(timezone(timedelta(hours=-3))).date()
import os,json,sqlite3,secrets,hashlib,hmac,time,smtplib,ssl
from email.message import EmailMessage
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[2]  # raiz do projeto (arquivo movido para backend/legado_v3)
DB=os.environ.get('DB_PATH',str(ROOT/'dados.sqlite3'))
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY,nome TEXT,farm TEXT,role TEXT,pw TEXT); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,email TEXT,expires INTEGER); CREATE TABLE IF NOT EXISTS invites(code TEXT PRIMARY KEY,email TEXT,farm TEXT,expires INTEGER); CREATE TABLE IF NOT EXISTS records(farm TEXT,kind TEXT,id TEXT,data TEXT,PRIMARY KEY(farm,kind,id));''')
def password(p,s=None):
 s=s or secrets.token_hex(16); return s+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),600000).hex()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def require(ok,msg='Operação inválida'):
 if not ok: raise ValueError(msg)
def rows(c,f,k): return [json.loads(r[0]) for r in c.execute('SELECT data FROM records WHERE farm=? AND kind=?',(f,k))]
def put(c,f,k,d): c.execute('INSERT OR REPLACE INTO records VALUES(?,?,?,?)',(f,k,d['id'],json.dumps(d,ensure_ascii=False)))
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'frontend/dist'),**kw)
 def do_GET(self):
  if self.path.startswith('/api/'): self.api(); return
  if not (ROOT/'frontend/dist'/urlparse(self.path).path.lstrip('/')).is_file(): self.path='/index.html'
  super().do_GET()
 def do_POST(self): self.api()
 def api(self):
  try:
   n=int(self.headers.get('Content-Length',0)); require(n<=100000,'Requisição muito grande'); d=json.loads(self.rfile.read(n)) if n else {}; p=urlparse(self.path).path; now=int(time.time()); email=str(d.get('email','')).strip().lower(); pw=str(d.get('senha','')); result={}
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if p in ['/api/register','/api/join'] and self.command=='POST':
     require('@' in email and len(pw)>=8 and d.get('nome','').strip(),'Informe nome, email e senha de 8 caracteres'); require(not c.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone(),'Email já cadastrado')
     if p.endswith('join'):
      code=digest(d.get('codigo','').strip()); i=c.execute('SELECT * FROM invites WHERE code=? AND email=? AND expires>?',(code,email,now)).fetchone(); require(i,'Convite inválido ou expirado'); farm=i['farm']; role='funcionario'; c.execute('DELETE FROM invites WHERE code=?',(code,))
     else: require(d.get('fazenda','').strip(),'Informe a fazenda'); farm=secrets.token_hex(12); role='gerente'; put(c,farm,'config',{'id':'farm','nome':d['fazenda']})
     c.execute('INSERT INTO users VALUES(?,?,?,?,?)',(email,d['nome'],farm,role,password(pw)))
    elif p=='/api/login' and self.command=='POST':
     u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone(); require(u and hmac.compare_digest(u['pw'],password(pw,u['pw'].split(':')[0])),'Credenciais inválidas'); token=secrets.token_urlsafe(32); c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),email,now+86400)); result={'token':token}
    else:
     token=self.headers.get('Authorization','').removeprefix('Bearer '); u=c.execute('SELECT users.* FROM users JOIN sessions USING(email) WHERE token=? AND expires>?',(digest(token),now)).fetchone(); require(u,'Sessão inválida'); f=u['farm']; manager=u['role']=='gerente'
     if p=='/api/state': result={k:rows(c,f,k) for k in ['bovinos','pastos','vacinas','vacinacoes','historico','tarefas','config','manejo']}; result['user']={k:u[k] for k in ['nome','email','role']}; result['equipe']=[dict(r) for r in c.execute('SELECT nome,email,role FROM users WHERE farm=?',(f,))]
     elif p=='/api/logout': c.execute('DELETE FROM sessions WHERE token=?',(digest(token),))
     elif p=='/api/invite':
      require(manager and '@' in email,'Sem permissão ou email inválido'); require(os.getenv('SMTP_HOST'),'Configure o SMTP para enviar convites'); code=secrets.token_urlsafe(12); msg=EmailMessage(); msg['From']=os.environ['SMTP_FROM']; msg['To']=email; msg['Subject']='Convite Gestão de Bovinos'; msg.set_content('Seu código de convite: '+code+'\nValidade: 48 horas. '+os.getenv('PUBLIC_URL','')); 
      with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],int(os.getenv('SMTP_PORT','465')),context=ssl.create_default_context(),timeout=15) as s:
       if os.getenv('SMTP_USER'): s.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
       s.send_message(msg)
      c.execute('INSERT INTO invites VALUES(?,?,?,?)',(digest(code),email,f,now+172800))
     elif p=='/api/batch' and self.command=='POST':
      k=d['kind']; x=d['data']; ids=d['ids']; require(isinstance(ids,list) and ids and len(ids)==len(set(ids)),'Seleção inválida'); animals=rows(c,f,'bovinos'); chosen=[a for a in animals if a['id'] in ids and a['situacao']=='Ativo']; require(len(chosen)==len(ids),'Animal inválido ou inativo')
      if k=='movimento':
       pasture=next((a for a in rows(c,f,'pastos') if a['id']==x.get('pasto')),None); require(pasture,'Pasto inválido'); require(sum(a['situacao']=='Ativo' and a['pasto']==pasture['nome'] and a['id'] not in ids for a in animals)+len(ids)<=pasture['capacidade'],'Capacidade insuficiente para o lote')
       for a in chosen:
        a['_origem']=a['pasto']; a['pasto']=pasture['nome']; put(c,f,'bovinos',{key:val for key,val in a.items() if key!='_origem'})
      elif k in ['agendar','vacinar']:
       require(any(v['nome']==x.get('vacina') for v in rows(c,f,'vacinas')),'Vacina inválida'); records=rows(c,f,'vacinacoes'); dt=x.get('dataAplicacao' if k=='vacinar' else 'dataPrevista',''); parsed=date.fromisoformat(dt); require(k!='vacinar' or parsed<=today(),'Data de aplicação futura')
       for a in chosen:
        pending=[r for r in records if r['animal']==a['id'] and r['vacina']==x['vacina'] and r['status']=='Pendente']; require(len(pending)<=1,'Existem agendamentos duplicados; revise os registros')
        if k=='agendar': require(not pending,'Animal já possui agendamento pendente')
        else: require(pending or not any(r['animal']==a['id'] and r['vacina']==x['vacina'] and r['status']=='Em dia' for r in records),'Animal já vacinado; agende nova dose')
        r=pending[0] if pending else {'id':secrets.token_hex(10),'animal':a['id'],'vacina':x['vacina'],'dataPrevista':dt}; r['status']='Em dia' if k=='vacinar' else 'Pendente';
        if k=='vacinar': r['dataAplicacao']=dt
        put(c,f,'vacinacoes',r)
      else: raise ValueError('Operação inválida')
      for a in chosen: put(c,f,'historico',{'id':secrets.token_hex(12),'animal':a['id'],'evento':k,'descricao':x.get('vacina',(a.get('_origem') or 'Sem pasto')+' → '+pasture['nome'] if k=='movimento' else ''),'data':time.strftime('%Y-%m-%d %H:%M'),'responsavel':u['email']})
     elif p=='/api/save'  and self.command=='POST':
      k=d['kind']; x=d['data']; require(k in ['bovinos','pastos','vacinas','vacinacoes','tarefas','movimento','manejo'],'Tipo inválido'); require(manager or k not in ['pastos','vacinas','tarefas'] or (k=='tarefas' and x.get('concluir')),'Sem permissão'); items=rows(c,f,k); old=next((a for a in items if a['id']==x.get('id')),None)
      if k=='bovinos':
       require(all(str(x.get(a,'')).strip() for a in ['id','marca','sexo','raca','peso','nascimento']),'Dados incompletos'); require(date.fromisoformat(x['nascimento'])<=today(),'A data de nascimento não pode ser posterior à data atual.'); require(not old or x.get('editar'),'Identificação já cadastrada'); x['pasto']=old['pasto'] if old else ''; x['situacao']=x.get('situacao','Ativo') if old else 'Ativo'
      elif k=='manejo':
       require(any(a['id']==x.get('animal') for a in rows(c,f,'bovinos')) and x.get('descricao','').strip() and x.get('categoria') in ['Cuidados diários','Lactação','Reprodução','Medicamento','Vermífugo','Outro'],'Dados de manejo inválidos'); require(date.fromisoformat(x['dataAplicacao'])<=today(),'Data futura'); x['responsavel']=u['email']; x['id']=secrets.token_hex(10)
      elif k=='movimento':
       animals=rows(c,f,'bovinos'); a=next((a for a in animals if a['id']==x['animal'] and a['situacao']=='Ativo'),None); pasture=next((a for a in rows(c,f,'pastos') if a['id']==x['pasto']),None); require(a and pasture,'Animal ou pasto inválido'); require(sum(b['pasto']==pasture['nome'] and b['situacao']=='Ativo' and b['id']!=a['id'] for b in animals)<pasture['capacidade'],'Pasto lotado'); a['pasto']=pasture['nome']; put(c,f,'bovinos',a)
      elif k=='pastos': require(x.get('nome','').strip() and int(x['capacidade'])>0 and not any(a['nome']==x['nome'] for a in items),'Pasto inválido ou duplicado'); x['capacidade']=int(x['capacidade'])
      elif k=='vacinas': require(x.get('nome','').strip(),'Informe a vacina')
      elif k=='vacinacoes':
       if old: x={**old,'status':'Em dia','dataAplicacao':x.get('dataAplicacao')}; require(x['dataAplicacao'] and date.fromisoformat(x['dataAplicacao'])<=today(),'Data de aplicação inválida')
       else: require(any(a['id']==x.get('animal') for a in rows(c,f,'bovinos')) and any(a['nome']==x.get('vacina') for a in rows(c,f,'vacinas')) and x.get('dataPrevista'),'Dados inválidos'); x['status']='Pendente'
      elif k=='tarefas':
       if x.get('concluir'): require(old and (manager or old['responsavel']==u['email']),'Sem permissão'); x={**old,'status':'Concluída'}
       else: require(manager and x.get('descricao') and c.execute('SELECT 1 FROM users WHERE farm=? AND email=?',(f,x.get('responsavel'))).fetchone(),'Tarefa inválida'); x['status']='Pendente'
      if k!='movimento': x['id']=x.get('id') or secrets.token_hex(10); put(c,f,k,x)
      put(c,f,'historico',{'id':secrets.token_hex(12),'animal':x.get('animal',x.get('id','')) if k in ['bovinos','movimento','vacinacoes','manejo'] else '', 'evento':k,'descricao':x.get('descricao',x.get('nome',x.get('pasto','Registro atualizado'))),'data':time.strftime('%Y-%m-%d %H:%M'),'responsavel':u['email']})
     else: raise ValueError('Rota inválida')
   self.reply(200,result)
  except (ValueError,KeyError,TypeError) as e: self.reply(400,{'error':str(e)})
  except Exception as e: print(type(e).__name__,flush=True); self.reply(500,{'error':'Falha no servidor ou envio de email'})
 def reply(self,status,data):
  b=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
if __name__=='__main__': ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Handler).serve_forever()
