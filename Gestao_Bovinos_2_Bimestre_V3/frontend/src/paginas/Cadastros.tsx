// Tipos de vacina e medicamentos: cadastros simples com inativação (sem exclusão).
import { useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../api/cliente'
import type { Lista, Medicamento, TipoVacina } from '../api/tipos'
import {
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
import type { Coluna } from '../componentes/ui'
import { useSessao } from '../estado/Sessao'
import { comNumeros, dadosDoFormulario, UNIDADES_DOSE } from '../util/formato'

interface ConfigCadastro<T> {
  titulo: string
  descricao: string
  rota: string
  modulo: 'vacinas' | 'medicamentos'
  singular: string
  numericos: string[]
  campos: (item?: T) => ReactNode
  colunas: Coluna<T>[]
  /** Converte campos de checkbox etc. antes de enviar. */
  preparar?: (d: Record<string, string | number>, form: HTMLFormElement) => Record<string, unknown>
}

function Cadastro<T extends { id: string; nome: string; ativo: boolean; motivo_inativacao: string | null }>({
  cfg,
}: {
  cfg: ConfigCadastro<T>
}) {
  const { pode } = useSessao()
  const [inativos, setInativos] = useState(false)
  const lista = useDados(() => api.get<Lista<T>>(cfg.rota + (inativos ? '' : '?ativo=true')).then((r) => r.itens), [inativos])
  const [editar, setEditar] = useState<T | null>(null)
  const [inativar, setInativar] = useState<T | null>(null)
  const [aviso, setAviso] = useState('')
  const [chave, setChave] = useState(0)
  const criar = useAcao()
  const edicao = useAcao()
  const reativar = useAcao()
  const preparar = (form: HTMLFormElement) => {
    const d = comNumeros(dadosDoFormulario(form), cfg.numericos)
    return cfg.preparar ? cfg.preparar(d, form) : d
  }

  return (
    <>
      <Cabecalho titulo={cfg.titulo} descricao={cfg.descricao} />
      <Mensagens sucesso={aviso} erro={reativar.erro} />
      {pode(`${cfg.modulo}.cadastrar`) && (
        <Painel titulo={`Cadastrar ${cfg.singular}`}>
          <Formulario
            key={chave}
            ocupado={criar.ocupado}
            erro={criar.erro}
            sucesso={criar.sucesso}
            aoEnviar={async (form) => {
              if (await criar.executar(() => api.post(cfg.rota, preparar(form)), 'Cadastro realizado.')) {
                setChave((c) => c + 1)
                void lista.recarregar()
              }
            }}
          >
            {cfg.campos()}
          </Formulario>
        </Painel>
      )}
      <Painel
        titulo="Cadastrados"
        acoes={
          <label className="check-inline">
            <input type="checkbox" checked={inativos} onChange={(e) => setInativos(e.target.checked)} /> Mostrar inativos
          </label>
        }
      >
        <Mensagens erro={lista.erro} />
        {lista.carregando && !lista.dados ? (
          <Carregando />
        ) : (
          <Tabela
            itens={lista.dados ?? []}
            vazio="Nenhum cadastro."
            linhaClasse={(x) => (x.ativo ? '' : 'linha-anulada')}
            colunas={[
              ...cfg.colunas,
              {
                titulo: 'Situação',
                valor: (x) => (x.ativo ? <Selo tom="verde">Ativo</Selo> : <Selo tom="cinza">Inativo</Selo>),
              },
            ]}
            acoes={(x) => (
              <>
                {x.ativo && pode(`${cfg.modulo}.editar`) && (
                  <button type="button" className="action-button" onClick={() => setEditar(x)}>
                    Editar
                  </button>
                )}
                {x.ativo && pode(`${cfg.modulo}.inativar`) && (
                  <button type="button" className="action-button" onClick={() => setInativar(x)}>
                    Inativar
                  </button>
                )}
                {!x.ativo && pode(`${cfg.modulo}.reativar`) && (
                  <button
                    type="button"
                    className="action-button"
                    onClick={async () => {
                      if (await reativar.executar(() => api.post(`${cfg.rota}/${x.id}/reativar`, {}))) {
                        setAviso(`${x.nome} reativado.`)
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
      <Dialogo titulo={`Editar ${editar?.nome ?? ''}`} aberto={editar !== null} aoFechar={() => setEditar(null)}>
        {editar && (
          <Formulario
            ocupado={edicao.ocupado}
            erro={edicao.erro}
            aoEnviar={async (form) => {
              if (await edicao.executar(() => api.patch(`${cfg.rota}/${editar.id}`, preparar(form)))) {
                setEditar(null)
                setAviso('Cadastro atualizado.')
                void lista.recarregar()
              }
            }}
          >
            {cfg.campos(editar)}
          </Formulario>
        )}
      </Dialogo>
      <DialogoMotivo
        titulo={`Inativar ${inativar?.nome ?? ''}`}
        aberto={inativar !== null}
        aoFechar={() => setInativar(null)}
        botao="Inativar"
        descricao={<p>O cadastro deixa de aparecer para novos registros; o histórico existente é preservado.</p>}
        aoConfirmar={async (d) => {
          await api.post(`${cfg.rota}/${inativar?.id}/inativar`, d)
          setAviso('Cadastro inativado.')
          void lista.recarregar()
          return true
        }}
      />
    </>
  )
}

const CFG_VACINA: ConfigCadastro<TipoVacina> = {
  titulo: 'Tipos de vacina',
  descricao: 'Vacinas utilizadas no controle sanitário do rebanho, com periodicidade de reforço.',
  rota: '/tipos-vacina',
  modulo: 'vacinas',
  singular: 'vacina',
  numericos: ['idade_minima_meses', 'idade_maxima_meses', 'intervalo_reforco_dias', 'intervalo_minimo_dias'],
  preparar: (d, form) => ({
    ...d,
    dose_unica: (form.elements.namedItem('dose_unica') as HTMLInputElement | null)?.checked ?? false,
  }),
  campos: (v) => (
    <>
      <Campo nome="nome" rotulo="Nome" obrigatorio maxLength={80} valor={v?.nome} />
      <Campo nome="sexo_indicado" rotulo="Sexo indicado" opcoes={['Ambos', 'Fêmea', 'Macho']} valor={v?.sexo_indicado} />
      <Campo nome="idade_indicada" rotulo="Idade indicada (texto)" maxLength={100} valor={v?.idade_indicada} placeholder="Ex.: 3 a 8 meses" />
      <Campo nome="idade_minima_meses" rotulo="Idade mínima (meses)" tipo="number" min={0} passo="1" valor={v?.idade_minima_meses} />
      <Campo nome="idade_maxima_meses" rotulo="Idade máxima (meses)" tipo="number" min={0} passo="1" valor={v?.idade_maxima_meses} />
      <Campo
        nome="intervalo_reforco_dias"
        rotulo="Reforço a cada (dias)"
        tipo="number"
        min={1}
        passo="1"
        valor={v?.intervalo_reforco_dias}
        ajuda="Deixe vazio se não houver reforço periódico."
      />
      <Campo nome="intervalo_minimo_dias" rotulo="Intervalo mínimo entre doses (dias)" tipo="number" min={1} passo="1" valor={v?.intervalo_minimo_dias} />
      <div className="form-group">
        <label className="check-inline">
          <input type="checkbox" name="dose_unica" defaultChecked={v?.dose_unica ?? false} /> Dose única
        </label>
      </div>
      <Campo nome="observacoes" rotulo="Observações" multilinha largo maxLength={500} valor={v?.observacoes} />
    </>
  ),
  colunas: [
    { titulo: 'Vacina', valor: (v) => v.nome },
    { titulo: 'Sexo', valor: (v) => v.sexo_indicado ?? 'Ambos' },
    { titulo: 'Idade', valor: (v) => v.idade_indicada ?? '—' },
    { titulo: 'Reforço', valor: (v) => (v.dose_unica ? 'Dose única' : v.intervalo_reforco_dias ? `a cada ${v.intervalo_reforco_dias} dias` : '—') },
  ],
}

const CFG_MEDICAMENTO: ConfigCadastro<Medicamento> = {
  titulo: 'Medicamentos',
  descricao: 'Medicamentos e vermífugos usados nos manejos, com período de carência.',
  rota: '/medicamentos',
  modulo: 'medicamentos',
  singular: 'medicamento',
  numericos: ['carencia_carne_dias', 'carencia_leite_dias'],
  campos: (m) => (
    <>
      <Campo nome="nome" rotulo="Nome comercial" obrigatorio maxLength={80} valor={m?.nome} />
      <Campo nome="principio_ativo" rotulo="Princípio ativo" maxLength={100} valor={m?.principio_ativo} />
      <Campo nome="apresentacao" rotulo="Apresentação" maxLength={100} valor={m?.apresentacao} placeholder="Ex.: frasco 500 mL" />
      <Campo nome="unidade_dose" rotulo="Unidade da dose" opcoes={UNIDADES_DOSE} valor={m?.unidade_dose} />
      <Campo nome="carencia_carne_dias" rotulo="Carência carne (dias)" tipo="number" min={0} passo="1" valor={m?.carencia_carne_dias} />
      <Campo nome="carencia_leite_dias" rotulo="Carência leite (dias)" tipo="number" min={0} passo="1" valor={m?.carencia_leite_dias} />
      <Campo nome="observacoes" rotulo="Observações" multilinha largo maxLength={500} valor={m?.observacoes} />
    </>
  ),
  colunas: [
    { titulo: 'Medicamento', valor: (m) => m.nome },
    { titulo: 'Princípio ativo', valor: (m) => m.principio_ativo ?? '—' },
    { titulo: 'Apresentação', valor: (m) => m.apresentacao ?? '—' },
    {
      titulo: 'Carência',
      valor: (m) =>
        [m.carencia_carne_dias != null && `carne ${m.carencia_carne_dias} d`, m.carencia_leite_dias != null && `leite ${m.carencia_leite_dias} d`]
          .filter(Boolean)
          .join(' · ') || '—',
    },
  ],
}

export function TiposVacina() {
  return <Cadastro cfg={CFG_VACINA} />
}

export function Medicamentos() {
  return <Cadastro cfg={CFG_MEDICAMENTO} />
}
