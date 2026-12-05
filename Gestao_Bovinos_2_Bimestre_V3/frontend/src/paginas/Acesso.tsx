// Login, cadastro do gerente (nova propriedade) e aceite de convite de funcionário.
import { useState } from 'react'
import { api } from '../api/cliente'
import { Campo, Formulario, Mensagens, useAcao } from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { dadosDoFormulario } from '../util/formato'

type Modo = 'login' | 'cadastro' | 'convite'

const TITULOS: Record<Modo, string> = {
  login: 'Entrar',
  cadastro: 'Cadastrar propriedade (gerente)',
  convite: 'Aceitar convite de funcionário',
}

export default function Acesso() {
  const { entrar, aviso } = useSessao()
  const [modo, setModo] = useState<Modo>(() => (new URLSearchParams(location.search).has('convite') ? 'convite' : 'login'))
  const [info, setInfo] = useState('')
  const acao = useAcao()
  const codigoUrl = new URLSearchParams(location.search).get('convite') ?? ''

  async function enviar(form: HTMLFormElement) {
    const d = dadosDoFormulario(form)
    if (modo !== 'login' && d.senha !== d.confirmacao) {
      acao.setErro('A confirmação da senha não confere.')
      return
    }
    delete d.confirmacao
    await acao.executar(async () => {
      if (modo === 'cadastro') await api.post('/auth/cadastro', d)
      if (modo === 'convite') await api.post('/auth/convites/aceitar', d)
      await entrar(d.email, d.senha)
      if (codigoUrl) history.replaceState(null, '', '/')
    })
  }

  function trocar(m: Modo) {
    acao.limpar()
    setInfo('')
    setModo(m)
  }

  return (
    <div className="tela-acesso">
      <div className="acesso-cartao panel">
        <div className="acesso-marca">
          <span aria-hidden="true">🐄</span>
          <div>
            <strong>Gestão de Bovinos</strong>
            <small>Controle individual do rebanho</small>
          </div>
        </div>
        <h1>{TITULOS[modo]}</h1>
        {aviso && modo === 'login' && <Mensagens erro={aviso} />}
        {info && <Mensagens sucesso={info} />}
        <Formulario
          key={modo}
          aoEnviar={enviar}
          botao={modo === 'login' ? 'Entrar' : 'Cadastrar e entrar'}
          ocupado={acao.ocupado}
          erro={acao.erro}
        >
          {modo !== 'login' && <Campo nome="nome" rotulo="Seu nome" obrigatorio largo maxLength={100} autoComplete="name" />}
          {modo === 'cadastro' && <Campo nome="fazenda" rotulo="Nome da fazenda" obrigatorio largo maxLength={100} />}
          <Campo nome="email" rotulo="E-mail" tipo="email" obrigatorio largo autoComplete="email" maxLength={254} />
          <Campo
            nome="senha"
            rotulo="Senha"
            tipo="password"
            obrigatorio
            largo
            autoComplete={modo === 'login' ? 'current-password' : 'new-password'}
            ajuda={modo === 'login' ? undefined : 'Mínimo de 8 caracteres.'}
          />
          {modo !== 'login' && (
            <Campo nome="confirmacao" rotulo="Confirme a senha" tipo="password" obrigatorio largo autoComplete="new-password" />
          )}
          {modo === 'convite' && (
            <Campo
              nome="codigo"
              rotulo="Código de convite"
              obrigatorio
              largo
              valor={codigoUrl}
              ajuda="Recebido por e-mail ou entregue pelo gerente. Use o mesmo e-mail do convite."
            />
          )}
        </Formulario>
        <div className="acesso-links">
          {modo !== 'login' && (
            <button type="button" className="link-button" onClick={() => trocar('login')}>
              Já tenho conta — entrar
            </button>
          )}
          {modo !== 'cadastro' && (
            <button type="button" className="link-button" onClick={() => trocar('cadastro')}>
              Sou gerente e quero cadastrar minha propriedade
            </button>
          )}
          {modo !== 'convite' && (
            <button type="button" className="link-button" onClick={() => trocar('convite')}>
              Recebi um convite de funcionário
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
