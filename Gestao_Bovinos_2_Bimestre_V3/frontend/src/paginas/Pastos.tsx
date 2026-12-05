// Cadastro de pastos e ocupação (alocações e transferências ficam em Movimentação de pastos).
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/cliente'
import type { Lista, Pasto } from '../api/tipos'
import {
  BarraOcupacao,
  Cabecalho,
  Campo,
  Carregando,
  Dialogo,
  DialogoMotivo,
  Formulario,
  Mensagens,
  Painel,
  Selo,
  Tabela,
  useAcao,
  useDados,
} from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { comNumeros, dadosDoFormulario, numero, TIPOS_PASTO } from '../util/formato'

function CamposPasto({ pasto }: { pasto?: Pasto }) {
  return (
    <>
      <Campo nome="nome" rotulo="Nome" obrigatorio maxLength={60} valor={pasto?.nome} />
      <Campo nome="tipo" rotulo="Tipo" opcoes={TIPOS_PASTO} valor={pasto?.tipo} />
      <Campo nome="capacidade" rotulo="Capacidade (cabeças)" tipo="number" obrigatorio min={1} passo="1" valor={pasto?.capacidade} />
      <Campo nome="area_ha" rotulo="Área (ha)" tipo="number" min="0" passo="0.01" valor={pasto?.area_ha} />
      <Campo nome="observacoes" rotulo="Observações" multilinha largo maxLength={500} valor={pasto?.observacoes} />
    </>
  )
}

export default function Pastos() {
  const { pode } = useSessao()
  const [mostrarInativos, setMostrarInativos] = useState(false)
  const lista = useDados(() => api.get<Lista<Pasto>>(mostrarInativos ? '/pastos' : '/pastos?ativo=true').then((r) => r.itens), [mostrarInativos])
  const [editar, setEditar] = useState<Pasto | null>(null)
  const [inativar, setInativar] = useState<Pasto | null>(null)
  const [aviso, setAviso] = useState('')
  const criar = useAcao()
  const edicao = useAcao()
  const reativar = useAcao()
  const [chave, setChave] = useState(0)

  return (
    <>
      <Cabecalho titulo="Pastos" descricao="Cadastro dos pastos e acompanhamento da ocupação.">
        {pode('movimentacoes.registrar') && (
          <Link to="/movimentacoes" className="primary-button">
            🔀 Movimentar bovinos
          </Link>
        )}
      </Cabecalho>
      <Mensagens sucesso={aviso} erro={reativar.erro} />

      {pode('pastos.cadastrar') && (
        <Painel titulo="Cadastrar pasto">
          <Formulario
            key={chave}
            ocupado={criar.ocupado}
            erro={criar.erro}
            sucesso={criar.sucesso}
            aoEnviar={async (form) => {
              const d = comNumeros(dadosDoFormulario(form), ['capacidade', 'area_ha'])
              if (await criar.executar(() => api.post('/pastos', d), 'Pasto cadastrado.')) {
                setChave((c) => c + 1)
                void lista.recarregar()
              }
            }}
          >
            <CamposPasto />
          </Formulario>
        </Painel>
      )}

      <Painel
        titulo="Pastos cadastrados"
        acoes={
          <label className="check-inline">
            <input type="checkbox" checked={mostrarInativos} onChange={(e) => setMostrarInativos(e.target.checked)} /> Mostrar
            inativos
          </label>
        }
      >
        <Mensagens erro={lista.erro} />
        {lista.carregando && !lista.dados ? (
          <Carregando />
        ) : (
          <Tabela
            itens={lista.dados ?? []}
            vazio="Nenhum pasto cadastrado."
            linhaClasse={(p) => (p.ativo ? '' : 'linha-anulada')}
            colunas={[
              { titulo: 'Pasto', valor: (p) => <Link to={`/bovinos?pasto_id=${p.id}&grupo=rebanho`}>{p.nome}</Link> },
              { titulo: 'Tipo', valor: (p) => p.tipo ?? '—' },
              { titulo: 'Área', valor: (p) => (p.area_ha ? `${numero(p.area_ha)} ha` : '—') },
              { titulo: 'Ocupação', valor: (p) => <BarraOcupacao ocupacao={p.ocupacao} capacidade={p.capacidade} /> },
              { titulo: 'Vagas', valor: (p) => p.vagas },
              {
                titulo: 'Situação',
                valor: (p) =>
                  !p.ativo ? (
                    <Selo tom="cinza">Inativo</Selo>
                  ) : p.vagas <= 0 ? (
                    <Selo tom="vermelho">Lotado</Selo>
                  ) : p.taxa_ocupacao >= 90 ? (
                    <Selo tom="amarelo">Quase lotado</Selo>
                  ) : (
                    <Selo tom="verde">Disponível</Selo>
                  ),
              },
            ]}
            acoes={(p) => (
              <>
                {p.ativo && pode('pastos.editar') && (
                  <button type="button" className="action-button" onClick={() => setEditar(p)}>
                    Editar
                  </button>
                )}
                {p.ativo && pode('pastos.inativar') && (
                  <button type="button" className="action-button" onClick={() => setInativar(p)}>
                    Inativar
                  </button>
                )}
                {!p.ativo && pode('pastos.reativar') && (
                  <button
                    type="button"
                    className="action-button"
                    onClick={async () => {
                      if (await reativar.executar(() => api.post(`/pastos/${p.id}/reativar`, {}))) {
                        setAviso(`Pasto ${p.nome} reativado.`)
                        void lista.recarregar()
                      }
                    }}
                  >
                    Reativar
                  </button>
                )}
              </>
            )}
          />
        )}
      </Painel>

      <Dialogo titulo={`Editar pasto ${editar?.nome ?? ''}`} aberto={editar !== null} aoFechar={() => setEditar(null)}>
        {editar && (
          <Formulario
            ocupado={edicao.ocupado}
            erro={edicao.erro}
            aoEnviar={async (form) => {
              const d = comNumeros(dadosDoFormulario(form), ['capacidade', 'area_ha'])
              if (await edicao.executar(() => api.patch(`/pastos/${editar.id}`, d))) {
                setEditar(null)
                setAviso('Pasto atualizado.')
                void lista.recarregar()
              }
            }}
          >
            <CamposPasto pasto={editar} />
          </Formulario>
        )}
      </Dialogo>

      <DialogoMotivo
        titulo={`Inativar pasto ${inativar?.nome ?? ''}`}
        aberto={inativar !== null}
        aoFechar={() => setInativar(null)}
        botao="Inativar"
        descricao={<p>Só é possível inativar pastos sem animais. Transfira os bovinos antes, se necessário.</p>}
        aoConfirmar={async (d) => {
          await api.post(`/pastos/${inativar?.id}/inativar`, d)
          setAviso('Pasto inativado.')
          void lista.recarregar()
          return true
        }}
      />
    </>
  )
}
