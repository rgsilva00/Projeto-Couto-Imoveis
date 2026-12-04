# UNIVERSIDADE FEDERAL DO RIO GRANDE DO NORTE
## DEPARTAMENTO DE ENGENHARIA DE COMUNICAÇÕES
### DISCIPLINA ENGENHARIA DE SOFTWARE

# Projeto da Disciplina Engenharia de Software
## Modelo de Documento de Requisitos

**Projeto:** Couto Imóveis — Gestão de Contratos e Cadastros de Inquilinos
**Aluno(a):** Rogério Emílio da Silva
**Fase:** III Unidade — Fase 03 (Desenvolvimento e Rastreabilidade)
**Versão:** 5.0 — documento completo (requisitos + especificação de casos de uso)
**Data:** 02/12/2026

---

## SUMÁRIO

**Identificação (capa)** — elementos pré-textuais

1. Introdução
2. Atores
3. Painel MVP
4. Estórias do Usuário
5. Matriz de Priorização de Requisitos (GUT) e Gerenciamento de Risco
6. Protótipo de Interfaces (Baixa Resolução)
7. Definição de Requisitos de Usuário — Casos de Uso
8. Diagrama de Classes
9. Validação de Requisitos — Regras de Negócio
10. Arquitetura da Fase 03 — Desenvolvimento e Implantação
11. Ambientes de Desenvolvimento e Produção
12. Rastreabilidade
12. Links — GitHub e Protótipo Executável
13. Referências

---

# 1. INTRODUÇÃO

## 1.1 Contexto e motivação

A Couto Imóveis opera hoje sobre um sistema legado em **VBA/Excel**. O legado preserva o que importa — o contrato em Word —, mas o Word acumula três papéis ao mesmo tempo: **rascunho, fonte dos dados e via final**. É essa confusão que produz cópias dispersas: cada arquivo é, ao mesmo tempo, dado e documento.

O sistema legado não tem banco de dados, não tem regras centralizadas, não tem versão, não tem documentação, não tem acesso simultâneo, não tem portabilidade e não tem sincronização. Os dados ficam em **abas de planilha** e os contratos/distratos são salvos em **Word, em pastas separadas**, o que produz cópias dispersas e inconsistência. Além disso, a estrutura aceita **apenas um locador por contrato**, forçando repetição manual e erros.

## 1.2 O problema que estamos resolvendo

O contexto não é "trocar o Excel por outro programa": é substituir um fluxo disperso por uma **fonte única, versionada, documentada e acessível em navegador**, com o documento entregue íntegro e não editável.

No novo modelo o Word deixa de ser fonte: os dados passam a viver em uma base única, o Word fica apenas como **modelo interno de geração** e o que chega às partes é um **PDF somente leitura** — abre, imprime e baixa, mas não se edita. O contrato ganha versão, integridade e rastreabilidade sem perder a formalidade do documento.

## 1.3 Escopo do sistema

O sistema cobre o núcleo **cadastro → associação → geração**:

| Etapa | O que faz |
|---|---|
| Cadastro | Inquilinos, locadores e imóveis em base única |
| Associação | Múltiplas partes por contrato (N locadores, N inquilinos) |
| Geração | Documento a partir de modelo interno, entregue em PDF somente leitura |
| Consulta | Filtros por status, período e partes; histórico de alterações |
| Acesso | Login por perfil, concessão/revogação pelo Suporte Técnico |

## 1.4 Objetivo geral

Desenvolver um sistema de gestão de contratos e cadastros que resolva as limitações do legado, entregando valor funcional em curto prazo por meio de um MVP coeso e evolutivo, utilizando **Python 3.13+**, **Django**, **AdminLTE v4+** e **PostgreSQL**.

## 1.5 Objetivos específicos e KPIs

| Objetivo específico | KPI |
|---|---|
| Reduzir tempo de elaboração de contrato | ≤ 5 minutos |
| Permitir múltiplos locadores por contrato | Sem limite fixo |
| Garantir acesso simultâneo | Mínimo 5 usuários |
| Eliminar inconsistência de dados | 1 fonte única sincronizada |
| Independer de Excel/VBA | Disponível em navegador |
| Disponibilizar controle de versão e documentação | Acessível e atualizado |

## 1.6  Fundamentação teórica

Cada decisão deste documento tem origem declarada. A tabela abaixo liga a decisão à obra que a sustenta e ao ponto onde ela aparece.

| Decisão do projeto | Base teórica | Onde aparece |
|---|---|---|
| Entender o problema antes de propor a solução | GREEVER (2021) — o problema por trás do problema | §1.2: a pergunta de Greever abre o documento |
| Requisitos expressos como estórias com critérios de aceitação | SOMMERVILLE (2011), cap. 4 — *Requirements engineering*; PRESSMAN; MAXIM (2016), *Understanding Requirements* | §4: EU-01 a EU-08 com critérios verificáveis |
| Priorização objetiva, não por opinião | Guia da disciplina (p. 6) — Matriz GUT; PRESSMAN; MAXIM (2016), *Risk Management* | §5: G × U × T + coluna de risco |
| Modelar antes de codificar | SOMMERVILLE (2011), cap. 5 — *System modeling*; PRESSMAN; MAXIM (2016), *Requirements Modeling* | §7 e §8: casos de uso e classes de domínio |
| Arquitetura em camadas com separação de responsabilidades | SOMMERVILLE (2011), cap. 6 — *Architectural design*; PRESSMAN; MAXIM (2016), *Architectural Design* | §10: Django MVT + PostgreSQL |
| Interface desenhada antes da implementação | PRESSMAN; MAXIM (2016), *User Interface Design*; GREEVER (2021) | §6: protótipos de baixa e alta resolução |
| Processo incremental, não cascata | SOMMERVILLE (2011), cap. 2 e 3; PRESSMAN; MAXIM (2016), *Process Models* | MVP evolutivo em três unidades |
| Testar por estratégia, não por acaso | SOMMERVILLE (2011), cap. 8 — *Software testing*; PRESSMAN; MAXIM (2016), *Software Testing Strategies* | §10.9 e §8 do documento de ambientes |
| Simplicidade e código que se mantém | GOODLIFFE (2019) | Escopo do MVP, exclusão lógica, ausência de features fora do quadro |
| Implantação e operação como parte do projeto | SOMMERVILLE (2011), cap. 7 — *Design and implementation* | §10 e documento de ambientes |

**Como a teoria foi usada, e não apenas citada:**

- **Greever** mudou o formato do documento: em vez de começar pela solução, começa pela pergunta "qual é o problema que estamos tentando resolver?" e só depois descreve o sistema. Também definiu o roteiro de demonstração como **conversa** — o cliente é convidado a discordar, não apenas a assistir.
- **Sommerville** e **Pressman** definiram a ordem dos artefatos: requisitos → modelagem → projeto → teste. A Fase 03 segue essa ordem, e não a ordem de conveniência.
- **Goodliffe** definiu o que **não** entra: nenhuma funcionalidade fora do quadro É/Não é/Faz/Não faz, mesmo que "fosse fácil". O MVP é pequeno de propósito.

---

# 2. ATORES

| Ator | Descrição | Objetivos com o sistema |
|---|---|---|
| **Gestor** | Dono da imobiliária. Decide e responde pelo negócio. | Cadastrar partes, montar contratos, acompanhar impacto, solicitar acessos ao Suporte Técnico. |
| **Operacional** | Toca o dia a dia do atendimento. | Consultar contratos, localizar documentos, apoiar a elaboração. |
| **Suporte Técnico** | Mantém o sistema. | Diagnosticar falhas, manter configuração e documentação, **executar concessão/revogação de acesso** por solicitação do Gestor. |
| **Inquilino** | Parte do contrato. | Visualizar e baixar **apenas a própria via**, em leitura. |

**Regra estruturante:** o **Gestor não concede nem revoga acesso diretamente**. Ele registra a solicitação; quem executa é o **Suporte Técnico**, com registro de quem pediu, quem executou e quando.

---

# 3. PAINEL MVP

## 3.1 O MVP é / não é / faz / não faz

| É ✅ | Não é ❌ |
|---|---|
| Ferramenta de validação de hipóteses, não produto final e estático | Sistema financeiro ou de cobrança |
| Conjunto coeso de funcionalidades que entrega valor real ao usuário | Substituição do Word como fonte de dados — o Word passa a ser apenas o modelo de geração; a via entregue é PDF somente leitura |
| Recurso de aprendizado contínuo com feedback real | Solução definitiva e completa em sua primeira versão |
| Sistema Web em Python 3.13+ com Django | Plataforma de BI, relatórios avançados ou integrações externas |
| Interface com AdminLTE v4+ | Banco distribuído/replicado — centralizado basta |
| Dados em PostgreSQL | — |
| Faz ✅ | Não faz ❌ |
| Cadastro de inquilinos, locadores e imóveis (Django + AdminLTE) | Cadastro e processamento de pagamentos |
| Múltiplas partes por contrato (Django ORM + Models) | Aprovação eletrônica ou assinatura digital |
| Geração de Word preenchido automaticamente (python-docx) **e entrega em PDF somente leitura — o inquilino não edita** | Alteração de dados diretamente no documento gerado |
| Controle de vigência, status e consultas | Emissão de notas fiscais ou boletos |
| Tela de acesso (Login) com RBAC — concessão e revogação executadas pelo Suporte Técnico, por solicitação do Gestor | Relatórios gerenciais avançados e exportação além de PDF |
| Autenticação + perfis (Django Auth) | Sincronização entre bancos separados — um banco central basta |
| Sincronismo nativo com o banco de dados | Migração automática de planilhas históricas |
| Exclusão lógica — preserva histórico | — |

## 3.2 Stack do MVP

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.13+ |
| Framework web | Django |
| Interface | AdminLTE v4+ |
| Banco | PostgreSQL |
| Servidor WSGI | Gunicorn |
| Segurança | CSRF nativo do Django + RBAC por perfil |

## 3.3 Restrições

**Regras de negócio:**

- O contrato gerado é **imutável** → ninguém edita o registro. Gestor e Operacional podem gerar uma nova versão; Inquilino e Suporte Técnico apenas visualizam e baixam o PDF.
- **Visibilidade por vínculo** → Gestor e Operacional veem todas as vias; o Inquilino vê apenas as suas; o Suporte Técnico não acessa contrato de negócio.
- **Acesso por solicitação** → quem concede e revoga é o Suporte Técnico, a partir de pedido registrado do Gestor.
- O Word é o modelo interno de geração; a via entregue é PDF somente leitura → alteração de dados só via cadastro mestre no sistema.
- Exclusão lógica → preserva histórico permanentemente.
- Múltiplos locadores e inquilinos por contrato.
- Dados de um contrato não podem ser reutilizados sem vínculo explícito.

**Aspectos legais:** validade jurídica do documento gerado · rastreabilidade e integridade · LGPD (CPF/CNPJ, endereço, contato) · definição prévia de qual fonte prevalece em caso de divergência.

---

# 4. ESTÓRIAS DO USUÁRIO

| ID | Estória | Prioridade (slide) | Tecnologia que entrega | Critérios de aceitação |
|---|---|---|---|---|
| EU-01 | Como **Gestor**, quero cadastrar inquilinos para reutilizar seus dados na elaboração de contratos, sem redigitar a cada novo contrato | Alta | Django Models + AdminLTE | Campos obrigatórios validados · CPF/CNPJ sem duplicidade · edição preserva vínculos · alterar cadastro não altera contrato já gerado |
| EU-02 | Como **Gestor**, quero associar vários locadores ao mesmo contrato, para registrar co-titularidade sem emitir um contrato por locador | Alta | Django ORM (relacionamentos) | Adição dinâmica · sem limite fixo · todos aparecem no contrato gerado · inclusão/remoção só antes da geração |
| EU-03 | Como **Gestor**, quero gerar o contrato em Word com os dados preenchidos automaticamente, para eliminar a digitação manual e o retrabalho | Alta | python-docx + PDF com edição desabilitada | Modelo padronizado · arquivo `CPF_Imóvel_vN_AAAAMMDD` · **PDF imutável: abre, imprime, baixa, não edita** · correção gera nova versão e preserva a anterior |
| EU-04 | Como **Operacional**, quero consultar contratos por status, período ou nome das partes, para localizar rapidamente o documento durante o atendimento | Média | Filtros AdminLTE + Django ORM | Filtros combináveis · resumo do contrato · abertura somente leitura |
| EU-05 | Como **Gestor**, quero solicitar ao Suporte Técnico a concessão ou a revogação de acesso de um usuário, para garantir que só pessoas autorizadas operem cadastros e contratos | Média | Django Auth + RBAC | Login e senha · 4 perfis · Gestor **não** concede direto · execução pelo Suporte Técnico com registro · Operacional com prazo revogável |
| EU-06 | Como **Gestor**, quero consultar o histórico de alterações, para saber quem mudou o quê e quando, sem risco de perda de informação | Baixa | Auditoria (Django) + log de acesso | Autor, data/hora e o que mudou · eventos de acesso auditáveis · exclusões lógicas visíveis · nenhum perfil apaga definitivamente |
| EU-07 | Como **Inquilino**, quero acessar a versão vigente do meu contrato em modo somente leitura, para conferir os dados e baixar a minha via sem depender da imobiliária | Média | Django Auth (perfil Inquilino) + download PDF | Acesso restrito aos contratos em que é parte · nenhuma ação de editar/excluir/gerar · download em PDF · apenas versão vigente |
| EU-08 | Como **Suporte Técnico**, quero acesso técnico a logs, configuração e documentação, para diagnosticar falhas e evoluir o sistema sem tocar nos contratos gerados | Média | Django Auth + Django Admin + logging | Acesso técnico registrado · concede/revoga só por solicitação · não cria/edita/exclui contrato · logs disponíveis · migração assistida |

---

# 5. MATRIZ DE PRIORIZAÇÃO DE REQUISITOS (GUT) E GERENCIAMENTO DE RISCO

## 5.1 Método adotado e justificativa

A disciplina apresenta a **Matriz GUT** (Gravidade × Urgência × Tendência) como técnica de priorização de requisitos e de backlog (`Projeto_III_Unidade.pdf`, p. 6). O modelo visual da Fase 03 (`Screenshot_207.png`) usa **Valor · Esforço · Risco · Urgência**.

**Adoção:** GUT como motor de cálculo, com **Risco** trazido para dentro da matriz.

| Critério | Escala | O que mede neste projeto |
|---|---|---|
| **G — Gravidade** | 1 (baixo) a 5 (crítico) | Impacto negativo se o requisito não existir (perda de contrato, brecha de acesso, retrabalho) |
| **U — Urgência** | 1 (pode esperar) a 5 (imediato) | Pressão de prazo: o que bloqueia a entrega da Fase 03 |
| **T — Tendência** | 1 (estável) a 5 (piora rápido) | Se o problema cresce sozinho com o volume de contratos |
| **Risco** | Baixo / Médio / Alto | Probabilidade × impacto de falha **durante** a implementação |

`Prioridade = G × U × T` → faixa de 1 a 125.

**Faixas de leitura:** 100–125 **Crítica** · 50–99 **Alta** · 25–49 **Média** · 1–24 **Baixa**.

**Por que GUT e não apenas Valor × Esforço:** GUT é o método da disciplina (defensável na avaliação), é objetivo e reprodutível, e sua "Gravidade" já é uma medida de impacto de risco — o que permite acoplar a coluna de Risco sem criar um segundo método concorrente.

## 5.2 Matriz de priorização

| # | Requisito / Estória | G | U | T | **GUT** | Faixa | Risco | Mitigação |
|---|---|---|---|---|---|---|---|---|
| 1 | **EU-03** — Gerar contrato imutável (PDF somente leitura) | 5 | 5 | 5 | **125** | Crítica | **Alto** — PDF editável ou contrato alterado após geração | Bloqueio de edição + registro imutável com hash no banco |
| 2 | **EU-05** — Concessão/revogação de acesso | 5 | 5 | 4 | **100** | Crítica | **Alto** — concessão direta pelo Gestor burla a regra | Bloqueio no backend + auditoria com solicitante e executor |
| 3 | **EU-01** — Cadastro de inquilinos | 4 | 4 | 4 | **64** | Alta | **Médio** — duplicidade de CPF/CNPJ | Validação de formulário + restrição `unique` no banco |
| 4 | **EU-02** — Múltiplos locadores por contrato | 4 | 4 | 3 | **48** | Média | **Médio** — contrato duplicado por locador | Relacionamento N:N no ORM; validação antes da geração |
| 5 | **EU-04** — Consultas por status/período/partes | 3 | 3 | 3 | **27** | Média | **Baixo** — consulta lenta com volume | Índices no PostgreSQL; paginação |
| 6 | **EU-06** — Histórico de alterações e acessos | 3 | 2 | 3 | **18** | Baixa | **Médio** — perda de rastreabilidade | Log de auditoria em tabela própria, somente inserção |
| 7 | **EU-07** — Área do inquilino (somente leitura) | 3 | 3 | 2 | **18** | Baixa | **Alto** — inquilino acessa contrato de terceiros | Filtro por vínculo no queryset + perfil Inquilino |
| 8 | **EU-08** — Administração técnica | 2 | 2 | 2 | **8** | Baixa | **Alto** — Suporte altera contrato de negócio | Permissões separadas; sem acesso a contrato de negócio |

**Nota de divergência com os slides:** na apresentação, EU-07 figura como Média. A GUT rebaixa para Baixa porque, depois de EU-03 pronto, a área do inquilino é uma tela de leitura sobre o mesmo registro — baixo esforço e baixa urgência. A divergência é intencional e está registrada.

## 5.3 Gerenciamento de risco do projeto

| Risco | Consequência | Como evitar | Responsável |
|---|---|---|---|
| Não concluir a dinâmica da Unidade II | Entregas incompletas ou ausentes | Partir do `projeto-couto.md` já congelado | Aluno |
| Não saber o que fazer em cada etapa | Entregas incompletas | Apropriação dos documentos do projeto e do guia da Fase 03 | Aluno |
| Ausência de gerência do tempo | Atraso na entrega | Planejar as entregas e monitorar esforço por artefato | Aluno |
| Pular etapas do projeto | Perda de qualidade e coesão; dificuldade de avançar | Desenvolver os artefatos na ordem: requisitos → casos de uso → classes → protótipo | Aluno |
| Escopo crescente | MVP inchado, entrega parcial | Fronteiras explícitas (quadro É/Não é/Faz/Não faz) | Aluno |
| Resistência do usuário à mudança | Baixa adesão na validação | Demonstração antecipada e envolvimento na validação | Aluno / Gestor |
| Perda do conhecimento do legado | Migração incompleta | Migração acompanhada pelo responsável atual | Suporte Técnico |
| Divergência entre documento gerado e cadastro | Contrato com dado divergente | Definir previamente qual fonte prevalece (o cadastro mestre) | Gestor / Operacional |

---

# 6. PROTÓTIPO DE INTERFACES (BAIXA RESOLUÇÃO)

## 6.1 Fluxo de navegação

`Login → Painel → Cadastro → Novo Contrato → Consultas`

Cada tela é um componente; a regra da disciplina é **2 estórias de usuário = 1 componente** e **4 estórias = 2 componentes** .

## 6.2 Telas e rastreabilidade

| Tela | Elementos principais | Estórias |
|---|---|---|
| **Acesso / Login** | Usuário · Senha · Entrar · redireciona conforme o perfil | EU-05 |
| **Painel Principal** | Acesso rápido: Novo Contrato, Cadastros, Consultas · Resumo: vigentes, vencidos, a vencer | — |
| **Cadastro de Partes** | Nome, CPF/CNPJ, endereço, contato · Salvar / Novo / Voltar | EU-01, EU-02 |
| **Novo Contrato** | Imóvel → locadores → inquilinos → vigência → **Gerar contrato (PDF)** | EU-02, EU-03 |
| **Consultas** | Filtros: nome, período, status · lista com resumo · abrir documento (somente leitura) · histórico | EU-04, EU-06 |
| **Área do Inquilino** | Meus contratos (só onde é parte) · Visualizar / Baixar — sem editar | EU-07 |
| **Administração Técnica** | Logs · Configuração · Documentação · Usuários (concessão/revogação por solicitação) | EU-05, EU-08 |

## 6.3 Nota sobre resolução

Este documento registra o **protótipo de baixa resolução** (wireframes em blocos, sem texto final). O **protótipo executável** usa alta fidelidade para validação com o usuário. Os dois convivem: o de baixa resolução valida escopo; o executável valida uso.

**Grade e composição:** 1440 × 900, 12 colunas, sidebar de 240 px, margem de 32 px. A regra da disciplina (2 estórias = 1 componente) foi aplicada assim: EU-01+EU-02 → Cadastro de Partes; EU-02+EU-03 → Novo Contrato; EU-04+EU-06 → Consultas; EU-05+EU-08 → Administração Técnica.

## 6.4 Wireframe do fluxo "Novo Contrato"

```
┌─────────────────────────────────────────────────────────────┐
│  Couto Imóveis · Novo Contrato                  [Gestor] ▾  │
├─────────────────────────────────────────────────────────────┤
│  ① Imóvel        ② Locadores      ③ Inquilinos   ④ Vigência │
│  ┌───────────┐   ┌───────────┐    ┌───────────┐  ┌────────┐ │
│  │ seleção   │ → │ + adicionar│ →  │ + adicionar│ →│ datas│ │
│  └───────────┘   └───────────┘    └───────────┘  └────────┘ │
│                                                             │
│                          [ Gerar contrato (PDF) ]           │
└─────────────────────────────────────────────────────────────┘
```

## 6.5 WIREFRAMES — PROTÓTIPO DE BAIXA RESOLUÇÃO

---

### 6.5.1 PRINCÍPIOS

#### 6.5.1.1 O que este documento é

Wireframe de **baixa resolução**: blocos, hierarquia e comportamento. Sem cor final, sem ícone decorado, sem texto de marketing. O objetivo é validar **escopo e fluxo** antes de existir código.

A alta fidelidade fica para o protótipo executável, na etapa de implementação.

#### 6.5.1.2 Regra de composição da disciplina

| Estórias | Componentes |
|---|---|
| 2 estórias | 1 componente |
| 4 estórias | 2 componentes |

Aplicado: EU-01+EU-02 → tela de Cadastro de Partes; EU-02+EU-03 → tela de Novo Contrato; EU-04+EU-06 → tela de Consultas; EU-05+EU-08 → Administração Técnica.

#### 6.5.1.3 Grade e medidas

| Item | Valor |
|---|---|
| Resolução de referência | 1440 × 900 |
| Grade | 12 colunas, gutter 24 px |
| Margem | 32 px |
| Sidebar | 240 px |
| Altura de linha do corpo | 1,5 |
| Raio de canto | 4 px |

#### 6.5.1.4 Cores (paleta validada na Unidade II)

| Papel | Hex | Uso no wireframe |
|---|---|---|
| Fundo | `#FFFFFF` | Área de conteúdo |
| Painel | `#E0E0EA` | Sidebar, cards, faixas |
| Título | `#162230` | Cabeçalhos |
| Corpo | `#3C3939` | Texto |
| Acento | `#58587F` | Bordas, links, ícones |
| Destaque | `#DEEBF7` | Caixa de informação |
| Dourado | `#D4A03C` | Só preenchimento (texto `#162230`) |
| Positivo | `#1F6B54` | Status vigente |
| Negativo | `#A33A3A` | Status vencido, erro |

Todos os pares ≥ 4,5:1. O wireframe é em cinza porque a cor entra na implementação — mas as **posições** de cor já estão definidas.

---

### 6.5.2 MAPA DE NAVEGAÇÃO

```mermaid
flowchart TD
    L[1. Login] --> P[2. Painel Principal]
    P --> C[3. Cadastro de Partes]
    P --> N[4. Novo Contrato]
    P --> Q[5. Consultas]
    P --> A[7. Administração Técnica]
    N --> G[4.5 Resultado: PDF gerado]
    Q --> D[5.1 Detalhe do Contrato]
    L -.perfil Inquilino.-> I[6. Área do Inquilino]
    I --> D
    A --> S[7.2 Solicitações de acesso]
```

**Regra de redirecionamento no login:**

| Perfil | Primeira tela |
|---|---|
| Gestor | Painel Principal |
| Operacional | Painel Principal (sem Administração) |
| Suporte Técnico | Administração Técnica |
| Inquilino | Área do Inquilino |

---

### 6.5.3 TELA 1 — ACESSO / LOGIN

**Estórias:** EU-05 · **Componente:** 1 de 2 (compartilhado com Administração)

```
┌──────────────────────────────────────────────────────────────────────┐
│                                                                      │
│                                                                      │
│                     ┌────────────────────────────┐                   │
│                     │  ▢  COUTO IMÓVEIS          │                   │
│                     │  Gestão de Contratos       │                   │
│                     │                            │                   │
│                     │  E-mail                    │                   │
│                     │  ┌──────────────────────┐  │                   │
│                     │  │                      │  │                   │
│                     │  └──────────────────────┘  │                   │
│                     │                            │                   │
│                     │  Senha                     │                   │
│                     │  ┌──────────────────────┐  │                   │
│                     │  │                  👁  │  │                   │
│                     │  └──────────────────────┘  │                   │
│                     │                            │                   │
│                     │  ┌──────────────────────┐  │                   │
│                     │  │      ENTRAR          │  │                   │
│                     │  └──────────────────────┘  │                   │
│                     │                            │                   │
│                     │  ⚠ usuário ou senha        │                   │
│                     │    inválidos               │                   │
│                     └────────────────────────────┘                   │
│                                                                      │
│              Couto Imóveis · Engenharia de Software/UFRN · 2026      │
└──────────────────────────────────────────────────────────────────────┘
```

#### 6.5.3.1 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Marca | bloco | Estática, canto superior do card |
| E-mail | input `email` | `autocomplete="username"`, obrigatório |
| Senha | input `password` | Botão de revelar; `autocomplete="current-password"` |
| Entrar | botão primário | Desabilita durante o POST; `{% csrf_token %}` |
| Erro | faixa `#A33A3A` | Mensagem **genérica** — não revela qual campo errou |

#### 6.5.3.2 Estados

| Estado | Aparência |
|---|---|
| Padrão | Card centrado, sem mensagem |
| Carregando | Botão com rótulo "Entrando…" e spinner |
| Erro | Faixa de erro acima do botão, foco no primeiro campo |
| Conta revogada | "Seu acesso foi revogado. Procure o Suporte Técnico." |

#### 6.5.3.3 Regras aplicadas

- **RN06** — todo acesso (sucesso ou falha) é registrado.
- **RN07** — o perfil Gestor não recebe permissão de concessão, mesmo autenticado.
- Sem cadastro público: não existe link "criar conta". O acesso nasce de uma solicitação (CU-02).

---

### 6.5.4 TELA 2 — PAINEL PRINCIPAL

**Estórias:** transversal · **Componente:** 1

```
┌────────────┬────────────────────────────────────────────────────────--─┐
│ COUTO      │  Painel                                  🔔   Rogério ▾   │
│ IMÓVEIS    ├─────────────────────────────────────────────────────────--┤
│            │                                                           │
│ ▸ Painel   │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐      │
│   Novo     │  │ VIGENTES │ │ A VENCER │ │ VENCIDOS │ │  NOVOS   │      │
│   Contrato │  │    12    │ │    3     │ │    1     │ │    2     │      │
│   Cadastros│  │  ▲ meta  │ │ 30 dias  │ │  ação    │ │ este mês │      │
│   Consultas│  └──────────┘ └──────────┘ └──────────┘ └──────────┘      │
│            │                                                           │
│            │  AÇÕES RÁPIDAS                                            │
│            │  ┌────────────────┐ ┌────────────────┐ ┌──────────────┐   │
│            │  │ + Novo Contrato│ │  Cadastros     │ │  Consultas   │   │
│            │  └────────────────┘ └────────────────┘ └──────────────┘   │
│            │                                                           │
│            │  CONTRATOS RECENTES                    [ ver todos → ]    │
│            │  ┌────────────────────────────────────────────────---───┐ │
│            │  │ Nº        │ Imóvel      │ Inquilino │ Status  │ Ações│ │
│            │  ├───────────┼─────────────┼───────────┼────────-┼──────┤ │
│            │  │ CTR-00012 │ R. das Acácias│ M. Silva │ ● vig. │ 👁 📄│ │
│            │  │ CTR-00011 │ Av. Rio Branco│ J. Costa │ ● vig. │ 👁 📄│ │
│            │  │ CTR-00010 │ R. Potiguar  │ A. Lima   │ ● venc.│ 👁 📄│ │
│            │  └───────────────────────────────────────────────────---┘ │
│            │                                                           │
│ ────────── │                                                           │  
│ Suporte ▾  │                                                           │
└────────────┴───────────────────────────────────────────────────--──────┘
```

#### 6.5.4.1 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Sidebar | navegação fixa | Itens variam por perfil |
| Cards de resumo | 4 cards | Números reais do banco, não decorativos |
| Ações rápidas | 3 botões | Atalhos para as telas de maior uso |
| Tabela recentes | lista | 5 últimos contratos; ações 👁 (ver) e 📄 (baixar PDF) |

#### 6.5.4.2 Sidebar por perfil

| Item | Gestor | Operacional | Suporte | Inquilino |
|---|---|---|---|---|
| Painel | ✅ | ✅ | ✅ | — |
| Novo Contrato | ✅ | ✅ | ❌ | ❌ |
| Cadastros | ✅ | ✅ | ❌ | ❌ |
| Consultas | ✅ | ✅ | ❌ | ❌ |
| Usuários | ✅ | ❌ | ❌ | ❌ |
| Meus Contratos | — | — | — | ✅ |
| Administração | ❌ | ❌ | ✅ | ❌ |

> **Usuários (Gestor):** concentra o pedido de acesso do CU-02 ("Usuários → Solicitar acesso"). O Gestor só registra a solicitação; a execução continua na Administração Técnica, com o Suporte (RN07).

#### 6.5.4.3 Estados

| Estado | Aparência |
|---|---|
| Base vazia | Cards com `0` e faixa "Nenhum contrato ainda. Comece cadastrando uma parte." |
| Carregando | Skeleton nos cards e na tabela |
| Erro | Faixa "Não foi possível carregar os indicadores. Tentar novamente." |

---

### 6.5.5 TELA 3 — CADASTRO DE PARTES

**Estórias:** EU-01, EU-02 · **Componente:** 1 de 1

```
┌────────────┬─────────────────────────────────────────────────────────┐
│ ▸ Cadastros│  Cadastros › Inquilino                    [ Voltar ]    │
│            ├─────────────────────────────────────────────────────────┤
│  Inquilinos│  ┌───────────────────────────────────────────────────┐  │
│  Locadores │  │  DADOS PESSOAIS                                   │  │
│  Imóveis   │  │                                                   │  │
│            │  │  Nome completo *                                  │  │
│            │  │  ┌─────────────────────────────────────────────┐  │  │
│            │  │  └─────────────────────────────────────────────┘  │  │
│            │  │                                                   │  │
│            │  │  CPF *                          Contato *         │  │
│            │  │  ┌───────────────────────┐     ┌──────────────┐   │  │
│            │  │  │ 000.000.000-00        │     │ (84) 9…      │   │  │
│            │  │  └───────────────────────┘     └──────────────┘   │  │
│            │  │  ⚠ CPF já cadastrado para "Maria S."              │  │
│            │  │                                                   │  │
│            │  │  Endereço *                                       │  │
│            │  │  ┌─────────────────────────────────────────────┐  │  │
│            │  │  │                                             │  │  │
│            │  │  └─────────────────────────────────────────────┘  │  │
│            │  └───────────────────────────────────────────────────┘  │
│            │                                                         │
│            │  ┌──────────┐  ┌──────────┐  ┌────────────────────┐     │
│            │  │  Salvar  │  │   Novo   │  │      Cancelar      │     │
│            │  └──────────┘  └──────────┘  └────────────────────┘     │
└────────────┴─────────────────────────────────────────────────────────┘
```

#### 6.5.5.1 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Abas laterais | navegação | Inquilinos · Locadores · Imóveis |
| Campos `*` | obrigatórios | Validação no blur e no submit |
| CPF | input mascarado | Valida dígito e **unicidade** (EU-01) |
| Erro inline | texto `#A33A3A` | Abaixo do campo; não usa só cor |
| Salvar | primário | Persiste e mantém na tela para cadastrar outro |
| Novo | secundário | Limpa o formulário |
| Cancelar | terciário | Volta à lista sem salvar |

#### 6.5.5.2 Estados

| Estado | Aparência |
|---|---|
| Novo | Formulário vazio, foco no primeiro campo |
| Edição | Campos preenchidos; aviso "Alterar o cadastro não altera contratos já gerados" |
| CPF duplicado | Erro inline + link "abrir cadastro existente" |
| Salvo | Faixa `#1F6B54` "Inquilino salvo." por 4 s |

#### 6.5.5.3 Regras aplicadas

- **RN10** — excluir é lógico; o botão diz "Arquivar", não "Excluir".
- **EU-01** — CPF sem duplicidade; edição preserva vínculos.
- **RN01** — aviso explícito de que o cadastro não reescreve contrato gerado.

---

### 6.5.6 TELA 4 — NOVO CONTRATO

**Estórias:** EU-02, EU-03 · **Componente:** 1 de 2 (com o resultado)

```
┌────────────┬─────────────────────────────────────────────────────────┐
│ ▸ Novo     │  Novo Contrato                          [ Cancelar ]    │
│   Contrato ├─────────────────────────────────────────────────────────┤
│            │  ① Imóvel  ──  ② Locadores  ──  ③ Inquilinos  ──  ④ Vigência
│            │  ●────────────●───────────────●──────────────────○      │
│            │                                                         │
│            │  ┌───────────────────────────────┐ ┌─────────────────┐  │
│            │  │ ③ INQUILINOS                  │ │  RESUMO         │  │
│            │  │                               │ │                 │  │
│            │  │  ┌─────────────────────────┐  │ │ Imóvel          │  │
│            │  │  │ + Adicionar inquilino   │  │ │ R. das Acácias  │  │
│            │  │  └─────────────────────────┘  │ │                 │  │
│            │  │                               │ │ Locadores (2)   │  │
│            │  │  1. Maria Silva       [x]     │ │ • J. Costa      │  │
│            │  │  2. Ana Lima          [x]     │ │ • R. Souza      │  │
│            │  │                               │ │                 │  │
│            │  │  (busca por nome ou CPF)      │ │ Inquilinos (2)  │  │
│            │  │  ┌─────────────────────────┐  │ │ • M. Silva      │  │
│            │  │  │ 🔍                      │  │ │ • A. Lima      │  │
│            │  │  └─────────────────────────┘  │ │                 │  │
│            │  └───────────────────────────────┘ │ Vigência        │  │
│            │                                    │ 01/01–31/12/27  │  │
│            │  [ ← Voltar ]        [ Avançar → ] │                 │  │
│            │                                    └─────────────────┘  │
└────────────┴─────────────────────────────────────────────────────────┘
```

#### 6.5.6.1 Passo 4 — vigência e geração

```
│            │  ④ VIGÊNCIA E CONDIÇÕES                                 │
│            │  ┌───────────────────────────────┐ ┌─────────────────┐  │
│            │  │ Início *        Fim *         │ │  RESUMO         │  │
│            │  │ ┌───────────┐  ┌───────────┐  │ │ ...             │  │
│            │  │ │ 01/01/2027│  │ 31/12/2027│  │ │                 │  │
│            │  │ └───────────┘  └───────────┘  │ │ Total de partes │  │
│            │  │                               │ │ 4               │  │
│            │  │ Valor mensal *                │ │                 │  │
│            │  │ ┌───────────────────────────┐ │ │                 │  │
│            │  │ │ R$                        │ │ │                 │  │
│            │  │ └───────────────────────────┘ │ │                 │  │
│            │  └───────────────────────────────┘ └─────────────────┘  │
│            │                                                         │
│            │  ⓘ O documento será gerado em PDF e não poderá ser     │
│            │    editado. Correções geram uma nova versão.            │
│            │                                                         │
│            │  [ ← Voltar ]        [ GERAR CONTRATO ]                 │
```

#### 6.5.6.2 Resultado (passo 4.5)

```
│            │  ┌───────────────────────────────────────────────────┐  │
│            │  │  ✓  CONTRATO GERADO                               │  │
│            │  │                                                   │  │
│            │  │  CTR-00013 · versão 1                             │  │
│            │  │  CPF_12345678900_ACACIAS_v1_20261202.pdf          │  │
│            │  │                                                   │  │
│            │  │  [ Baixar PDF ]   [ Ver contrato ]   [ Novo ]     │  │
│            │  │                                                   │  │
│            │  │  🔒 Este contrato é imutável.                      │  │
│            │  └───────────────────────────────────────────────────┘  │
```

#### 6.5.6.3 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Stepper | 4 etapas | Só avança com a etapa válida |
| Painel de resumo | fixo à direita | Sempre visível; reflete as escolhas |
| Adicionar inquilino | modal de busca | Busca por nome/CPF no cadastro existente |
| Remover parte | ícone `[x]` | Só antes da geração |
| Aviso de imutabilidade | caixa `#DEEBF7` | Texto fixo, não dispensável |
| Gerar contrato | primário | Desabilitado até as 4 etapas estarem válidas |

#### 6.5.6.4 Estados

| Estado | Aparência |
|---|---|
| Etapa incompleta | Botão "Avançar" desabilitado + motivo em texto |
| Sem partes | "Adicione ao menos 1 locador e 1 inquilino" |
| Gerando | Botão "Gerando…" + bloqueio do formulário |
| Erro na geração | Faixa `#A33A3A`, nada é persistido |
| Sucesso | Tela de resultado com download |

#### 6.5.6.5 Regras aplicadas

- **RN03** — N locadores e N inquilinos.
- **RN04** — nome do arquivo no padrão.
- **RN01/RN05** — aviso de imutabilidade antes de gerar, não depois.
- **RN06** — geração registrada na auditoria.

---

### 6.5.7 TELA 5 — CONSULTAS E HISTÓRICO

**Estórias:** EU-04, EU-06 · **Componente:** 1 de 2 (com o detalhe)

```
┌────────────┬─────────────────────────────────────────────────────────┐
│ ▸ Consultas│  Consultas                                              │
│            ├─────────────────────────────────────────────────────────┤
│            │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────┐ │
│            │  │ 🔍 Nome/CPF│ │ Período ▾  │ │ Status  ▾  │ │Filtrar│ │
│            │  └────────────┘ └────────────┘ └────────────┘ └───────┘ │
│            │                                                         │
│            │  ┌───────────────────────────────────────────────────┐  │
│            │  │ Nº      │ Imóvel     │ Parte      │ Status │ Ações│  │
│            │  ├─────────┼────────────┼────────────┼────────┼──────┤  │
│            │  │ CTR-0013│ Acácias    │ M. Silva   │ ● vig. │ 👁 📄│  │
│            │  │ CTR-0012│ Rio Branco │ J. Costa   │ ● vig. │ 👁 📄│  │
│            │  │ CTR-0010│ Potiguar   │ A. Lima    │ ● venc.│ 👁 📄│  │
│            │  └───────────────────────────────────────────────────┘  │
│            │  12 registros            ‹ 1 2 3 ›                      │
└────────────┴─────────────────────────────────────────────────────────┘
```

#### 6.5.7.1 Detalhe (painel lateral)

```
│            │  ┌──────────────────────────────┐                       │
│            │  │ CTR-0013                  ✕  │                       │
│            │  │ ──────────────────────────── │                       │
│            │  │ Imóvel: R. das Acácias       │                       │
│            │  │ Vigência: 01/01–31/12/2027   │                       │
│            │  │ Valor: R$ 1.800,00           │                       │
│            │  │ Status: ● vigente            │                       │
│            │  │                              │                       │
│            │  │ PARTES                       │                       │
│            │  │ Locadores: J. Costa, R. Souza│                       │
│            │  │ Inquilinos: M. Silva, A. Lima│                       │
│            │  │                              │                       │
│            │  │ DOCUMENTO                    │                       │
│            │  │ v1 · 02/12/2026 · 🔒          │                       │
│            │  │ [ Visualizar ] [ Baixar PDF ]│                       │
│            │  │                              │                       │
│            │  │ [ Histórico ]                │                       │
│            │  └──────────────────────────────┘                       │
```

#### 6.5.7.2 Aba Histórico

| Coluna | Exemplo |
|---|---|
| Data/hora | 02/12/2026 14:32 |
| Usuário | Rogério (Gestor) |
| Evento | CONTRATO_GERADO |
| Detalhe | versão 1 · hash `a3f9…` |

#### 6.5.7.3 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Filtros | combináveis | Nome/CPF + período + status |
| Tabela | lista paginada | 10 por página |
| Ver (👁) | ação | Abre o detalhe em painel lateral |
| PDF (📄) | ação | Baixa a versão vigente |
| Histórico | aba | Só leitura; nunca edita |

#### 6.5.7.4 Estados

| Estado | Aparência |
|---|---|
| Sem filtro | Últimos 10 contratos |
| Sem resultado | "Nenhum contrato encontrado. Ajuste os filtros." |
| Carregando | Skeleton de 5 linhas |
| Erro | Faixa com "Tentar novamente" |

#### 6.5.7.5 Regras aplicadas

- **RN02** — o Operacional vê tudo; o Inquilino não chega a esta tela.
- **RN01** — nenhuma ação de editar contrato existe aqui.
- **EU-04** — filtros combináveis.

---

### 6.5.8 TELA 6 — ÁREA DO INQUILINO

**Estórias:** EU-07 · **Componente:** 1

```
┌────────────┬─────────────────────────────────────────────────────────┐
│ COUTO      │  Meus Contratos                            Maria ▾      │
│ IMÓVEIS    ├─────────────────────────────────────────────────────────┤
│            │                                                         │
│ ▸ Meus     │  ┌───────────────────────────────────────────────────┐  │
│   Contratos│  │ R. das Acácias · Ap. 302                          │  │
│            │  │ Vigência: 01/01/2027 – 31/12/2027                 │  │
│            │  │ Status: ● vigente                                 │  │
│            │  │                                                   │  │
│            │  │ [ Visualizar ]        [ Baixar PDF ]              │  │
│            │  └───────────────────────────────────────────────────┘  │
│            │                                                         │
│            │  ⓘ Você tem acesso somente para leitura.               │
│            │    Para corrigir algum dado, procure a imobiliária.     │
└────────────┴─────────────────────────────────────────────────────────┘
```

#### 6.5.8.1 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Lista | cards | Apenas contratos em que é parte |
| Visualizar | ação | Abre o PDF no navegador |
| Baixar PDF | ação | Download |
| Aviso | faixa `#DEEBF7` | Explica por que não há edição |

#### 6.5.8.2 Estados

| Estado | Aparência |
|---|---|
| Sem contrato | "Nenhum contrato vinculado ao seu cadastro." |
| Contrato vencido | Card com faixa `#A33A3A` e aviso |
| Acesso revogado | Redireciona ao login com mensagem |

#### 6.5.8.3 Regras aplicadas

- **RN02** — filtro por vínculo no queryset, não na tela.
- **EU-07** — nenhuma ação de editar, excluir ou gerar.
- **RN05** — só a versão vigente é exibida.

---

### 6.5.9 TELA 7 — ADMINISTRAÇÃO TÉCNICA

**Estórias:** EU-05, EU-08 · **Componente:** 1 de 2

```
┌────────────┬─────────────────────────────────────────────────────────┐
│ ▸ Admin.   │  Administração Técnica                                  │
│   Técnica  ├─────────────────────────────────────────────────────────┤
│            │  [ Logs ] [ Configuração ] [ Documentação ] [ Usuários ]│
│            │  ─────────────────────────────────────────────────────  │
│            │                                                         │
│            │  SOLICITAÇÕES PENDENTES                       (2)       │
│            │  ┌───────────────────────────────────────────────────┐  │
│            │  │ Solicitante │ Alvo     │ Ação    │ Perfil │ Prazo │  │
│            │  ├─────────────┼──────────┼─────────┼────────┼──────-┤  │
│            │  │ R. (Gestor) │ J. Costa │ Conceder│ Operac.│ 90 d  │  │
│            │  │ R. (Gestor) │ A. Lima  │ Revogar │ Inquil.│  —    │  │
│            │  └───────────────────────────────────────────────────┘  │
│            │                                                         │
│            │  ⓘ Você executa o que o Gestor solicitou. O registro   │
│            │    guarda quem pediu, quem executou e quando.           │
│            │                                                         │
│            │  [ Recusar ]                        [ Executar ]        │
└────────────┴─────────────────────────────────────────────────────────┘
```

#### 6.5.9.1 Abas

| Aba | Conteúdo | Estória |
|---|---|---|
| Logs | Erros e eventos recentes | EU-08 |
| Configuração | Parâmetros do sistema (somente leitura no MVP) | EU-08 |
| Documentação | Versão do código e manual | EU-08 |
| Usuários | Solicitações pendentes e histórico de acessos | EU-05 |

#### 6.5.9.2 Modal — Recusar

```
│  ┌───────────────────────────────────────────┐
│  │  Recusar solicitação                   ✕  │
│  │  ─────────────────────────────────────────│
│  │  Motivo *                                 │
│  │  ┌─────────────────────────────────────┐  │
│  │  │                                     │  │
│  │  └─────────────────────────────────────┘  │
│  │  [ Cancelar ]            [ Confirmar ]    │
│  └───────────────────────────────────────────┘
```

#### 6.5.9.3 Componentes

| Elemento | Tipo | Comportamento |
|---|---|---|
| Abas | navegação | 4 seções |
| Tabela de pendentes | lista | Ordenada por data; mostra prazo |
| Executar | primário | Aplica a mudança e audita |
| Recusar | secundário | Exige motivo |

#### 6.5.9.4 Estados

| Estado | Aparência |
|---|---|
| Sem pendências | "Nenhuma solicitação pendente." |
| Executando | Botão "Executando…" e linha bloqueada |
| Concluído | Linha sai da lista + faixa de confirmação |
| Erro | Faixa `#A33A3A` com o motivo |

#### 6.5.9.5 Regras aplicadas

- **RN07** — o Suporte executa; o Gestor só solicita.
- **RN08** — solicitante, executor, perfil e prazo ficam registrados.
- **RN02** — o Suporte não vê contrato de negócio nesta tela.
- **RN09** — prazo obrigatório para o perfil Operacional.

---

### 6.5.10 MATRIZ DE RASTREABILIDADE

| Tela | Estórias | Componentes | Regras |
|---|---|---|---|
| 1. Login | EU-05 | 1 de 2 | RN06, RN07 |
| 2. Painel | — | 1 | RN02 |
| 3. Cadastro de Partes | EU-01, EU-02 | 1 | RN03, RN10 |
| 4. Novo Contrato | EU-02, EU-03 | 1 de 2 | RN01, RN03, RN04, RN05, RN06 |
| 5. Consultas | EU-04, EU-06 | 1 de 2 | RN01, RN02 |
| 6. Área do Inquilino | EU-07 | 1 | RN02, RN05 |
| 7. Administração Técnica | EU-05, EU-08 | 1 de 2 | RN02, RN07, RN08, RN09 |

**Cobertura:** 8 de 8 estórias têm tela. 2 casos de uso têm fluxo completo desenhado.

---

### 6.5.11 ACESSIBILIDADE

| Requisito | Aplicação |
|---|---|
| Contraste | Todos os pares ≥ 4,5:1 (paleta da Unidade II) |
| Foco visível | Anel `#58587F` de 2 px em todo elemento focável |
| Rótulos | Todo campo tem `<label>` associado; placeholder não substitui rótulo |
| Erro | Texto + ícone, nunca só cor |
| Teclado | Fluxo completo sem mouse; ordem de tabulação segue a leitura |
| Alvo de toque | Mínimo 44 × 44 px |
| Movimento | Sem animação essencial; respeita `prefers-reduced-motion` |

---

# 7. DEFINIÇÃO DE REQUISITOS DE USUÁRIO — CASOS DE USO

## 7.1 Atores e casos de uso

| Ator | Casos de uso |
|---|---|
| Gestor | Autenticar · Gerar contrato · Solicitar acesso · Consultar histórico · Consultar contratos |
| Operacional | Autenticar · Gerar contrato · Consultar contratos |
| Suporte Técnico | Autenticar · Conceder/revogar acesso · Administrar sistema |
| Inquilino | Autenticar · Consultar a própria via |

## 7.2 Diagrama de casos de uso

```mermaid
flowchart LR
  G((Gestor))
  O((Operacional))
  S((Suporte Técnico))
  I((Inquilino))

  UC0[[Autenticar]]
  UC1[[Gerar contrato imutável]]
  UC2[[Solicitar acesso]]
  UC3[[Conceder / revogar acesso]]
  UC4[[Consultar contratos]]
  UC5[[Consultar a própria via]]
  UC6[[Consultar histórico]]

  G --> UC0
  O --> UC0
  S --> UC0
  I --> UC0

  G --> UC1
  O --> UC1
  G --> UC2
  S --> UC3
  S -.->|recebe solicitação| UC2
  G --> UC4
  O --> UC4
  I --> UC5
  G --> UC6
```

**Especificações detalhadas:** arquivo `Especificacao_de_Casos_de_Uso.md`
- **CU-01 — Gerar Contrato Imutável** (base: EU-03), com tela de login prévia
- **CU-02 — Conceder/Revogar Acesso** (base: EU-05), com tela de login prévia

## 7.3 Resumo das especificações

| Caso de uso | Ator primário | Pré-condição | Pós-condição |
|---|---|---|---|
| CU-01 · Gerar contrato imutável | Gestor (ou Operacional) | Usuário autenticado com perfil autorizado | Contrato registrado como imutável + PDF gerado e disponível para download |
| CU-02 · Conceder/revogar acesso | Suporte Técnico | Solicitação registrada pelo Gestor | Acesso concedido/revogado com registro de solicitante, executor, perfil e prazo |

---

## 7.4 ESPECIFICAÇÃO DOS CASOS DE USO

Modelo de Especificação de Caso de Uso 

**Casos de uso especificados:**
- **CU-01 — Gerar Contrato Imutável**
- **CU-02 — Conceder / Revogar Acesso de Usuário**

> Ambos são precedidos pela **tela de login**, que identifica o perfil e libera apenas as ações daquele perfil. O login não é um passo cerimonial: é o que garante que o contrato só seja gerado por quem pode gerar e que o acesso só seja concedido por quem pode conceder.

**Formato adotado:** modelo da disciplina elenca os seguintes pontos considerados importantes e por ordem de relevância — Descrição, Resultado desejado, Objetivos do usuário, Participantes/Papéis, Dependências, Cenários, Fluxo de Trabalho, Requisitos e Notas de Implementação.

---

### 7.4.1 CONFORMIDADE COM O MODELO

Campos exigidos — *DESCRIÇÃO DE CASO DE USO: REALIZAR INSCRIÇÃO* — e onde cada um é atendido.

| Campo do modelo | Onde está (CU-01) | Onde está (CU-02) |
|---|---|---|
| Nome do caso de uso | §3.1 | §4.1 |
| Sumário | §3.1 | §4.1 |
| Ator primário | §3.1 | §4.1 |
| Precondições | §3.1 | §4.1 |
| Fluxo Principal | §3.2 | §4.2 |
| Fluxo Alternativo | §3.3 | §4.3 |
| Pós-condições | §3.1 | §4.1 |
| Regras de negócio | §3.4 | §4.4 |

**Campos complementares** presentes em §3.1 e §4.1: Descrição, Resultado desejado, Objetivos do usuário, Participantes/Papéis, Dependências. Em §3.5/§4.5 ficam os Requisitos atendidos e em §3.6/§4.6 as Notas de Implementação.

**Observação sobre a ordem dos campos:** a tabela de identificação reúne Nome, Sumário, Ator primário, Precondições e Pós-condições; os fluxos vêm logo depois, em seções próprias. É a mesma ordem lógica do modelo, com o fluxo destacado do quadro para não comprimir 16 passos em uma célula.

---

### 7.4.2 TELA DE LOGIN — PRÉ-CONDIÇÃO COMUM AOS DOIS CASOS

| Campo | Conteúdo |
|---|---|
| Nome | Autenticar |
| Ator | Todos os perfis |
| Objetivo | Identificar o usuário e determinar o que ele pode fazer |
| Entradas | Identificador (e-mail ou usuário) · Senha |
| Saídas | Sessão autenticada + perfil + redirecionamento |

**Fluxo de autenticação:**

1. O ator abre o sistema e recebe a tela de login.
2. Informa o identificador (e-mail ou usuário) e a senha; o e-mail é o formato
   preferencial e o usuário existe para apoio técnico e para as contas de
   demonstração.
3. O sistema valida as credenciais (Django Auth) e verifica se a conta está ativa.
4. O sistema identifica o perfil e **redireciona**:

| Perfil | Destino após o login |
|---|---|
| **Gestor** | Painel Principal (com Novo Contrato, Cadastros, Consultas, Histórico) |
| **Operacional** | Painel Principal (com Novo Contrato e Consultas; sem administração) |
| **Suporte Técnico** | Administração Técnica (logs, configuração, documentação, usuários) |
| **Inquilino** | Área do Inquilino (apenas as próprias vias, em leitura) |

5. O sistema registra o evento de acesso na auditoria (RN06).

**Fluxos alternativos do login:**

| Código | Situação | Comportamento |
|---|---|---|
| A1 | Credenciais inválidas | Mensagem genérica ("usuário ou senha inválidos"); tentativa registrada; sem revelar qual campo errou |
| A2 | Conta inativa ou acesso revogado | Bloqueio com mensagem de acesso revogado; evento registrado |
| A3 | Sessão expirada durante o uso | Redireciona ao login preservando a intenção, quando possível |

**Regras aplicadas no login:**

- **RN02** — o perfil determina o conjunto de dados visível.
- **RN06** — todo acesso é registrado.
- **RN07** — o perfil Gestor não recebe permissão de concessão de acesso, mesmo autenticado.

---

### 7.4.3 CU-01 — GERAR CONTRATO IMUTÁVEL

#### 7.4.3.1 Identificação do Caso de Uso

| Campo | Conteúdo |
|---|---|
| **Nome do caso de uso** | Gerar Contrato Imutável |
| **Identificador** | CU-01 |
| **Descrição** | O Gestor (ou o Operacional) monta um contrato a partir de um imóvel cadastrado, associa os locadores e inquilinos, define a vigência e gera o documento. O sistema produz o Word a partir do modelo interno e entrega um **PDF somente leitura**. O registro gerado torna-se **imutável**: não se edita o contrato, gera-se uma nova versão. |
| **Sumário** | O ator autenticado seleciona um imóvel, adiciona as partes e a vigência, e o sistema gera o contrato em PDF com edição desabilitada, preservando o registro. |
| **Ator primário** | Gestor |
| **Atores secundários** | Operacional (mesmo fluxo, com as mesmas permissões de geração); Inquilino (recebe a via, em leitura) |
| **Resultado desejado** | Contrato registrado, versionado e disponível em PDF que abre, imprime e baixa — mas não se edita. |
| **Objetivos do usuário** | Eliminar a digitação manual e o retrabalho; garantir que a via entregue seja a mesma que foi gerada; não perder o histórico quando houver correção. |
| **Participantes / Papéis** | Gestor e Operacional (executam); Suporte Técnico (não participa — não acessa contrato de negócio); Inquilino (consome a via). |
| **Dependências** | CU de autenticação (login); cadastro prévio de imóvel, locadores e inquilinos; existência do modelo Word interno. |
| **Pré-condições** | 1. Usuário autenticado com perfil Gestor ou Operacional. 2. Imóvel cadastrado e ativo. 3. Ao menos um locador e um inquilino cadastrados. 4. Modelo Word interno disponível. |
| **Pós-condições** | 1. Contrato persistido com status e versão. 2. PDF gerado, com hash registrado. 3. Registro marcado como imutável. 4. Evento de geração na auditoria. 5. Via disponível para download ao Inquilino vinculado. |

#### 7.4.3.2 Fluxo Principal (Fluxo de Trabalho)

1. O ator acessa a **tela de login** e informa e-mail e senha. *(ver pré-condição comum)*
2. O sistema autentica, identifica o perfil **Gestor** ou **Operacional** e redireciona ao Painel Principal.
3. O ator seleciona **Novo Contrato**.
4. O sistema apresenta o formulário em quatro etapas: **Imóvel → Locadores → Inquilinos → Vigência**.
5. O ator seleciona o **imóvel** entre os cadastrados.
6. O ator **adiciona um ou mais locadores** (RN03).
7. O ator **adiciona um ou mais inquilinos** (RN03).
8. O ator define **vigência** (início e fim), valor e condições.
9. O sistema valida os dados: partes obrigatórias, vigência coerente, campos completos.
10. O sistema gera o documento **Word** a partir do modelo interno, preenchido com os dados do cadastro (RN05).
11. O sistema converte o documento em **PDF com edição desabilitada** (RN05).
12. O sistema nomeia o arquivo no padrão `CPF_Imóvel_vN_AAAAMMDD` (RN04) e calcula o `hash_sha256`.
13. O sistema persiste o contrato e o documento gerado, marcando o registro como **imutável** (RN01).
14. O sistema registra o evento na auditoria: autor, data/hora, contrato e versão (RN06).
15. O sistema exibe a confirmação e disponibiliza o **download do PDF**.
16. O caso de uso termina.

#### 7.4.3.3 Fluxos Alternativos (Cenários)

| Código | Situação | Comportamento |
|---|---|---|
| **A1** | Perfil sem permissão de geração (Suporte Técnico ou Inquilino) | O sistema **não** exibe a ação "Novo Contrato"; se houver acesso direto à URL, bloqueia no backend e registra a tentativa (RN02, RN07) |
| **A2** | Dados obrigatórios ausentes (RN03) | O sistema destaca os campos e retorna ao passo correspondente; nada é gerado |
| **A3** | Menos de um locador ou de um inquilino | O sistema impede a geração e informa a exigência de ao menos uma parte de cada tipo |
| **A4** | Vigência inválida (fim anterior ao início) | O sistema recusa e retorna ao passo 8 |
| **A5** | Falha na geração do documento | O sistema informa o erro e **não persiste** contrato parcial; nada é consumido |
| **A6** | Necessidade de correção após a geração | O ator **não edita**: gera uma **nova versão** (`vN+1`); a versão anterior é preservada (RN01) |
| **A7** | Tentativa de editar o PDF gerado | O arquivo não permite edição; a alteração só ocorre pelo cadastro mestre, gerando nova versão (RN05) |
| **A8** | Sessão expira durante o preenchimento | O sistema redireciona ao login; os dados em tela podem ser perdidos e o ator recomeça |

#### 7.4.3.4 Regras de Negócio

| ID | Regra |
|---|---|
| **RN01** | O contrato gerado é imutável: ninguém edita o registro. Correção gera nova versão e preserva a anterior. |
| **RN02** | Visibilidade por vínculo: Gestor e Operacional veem todas as vias; o Inquilino vê apenas as suas; o Suporte Técnico não acessa contrato de negócio. |
| **RN03** | Múltiplos locadores e inquilinos por contrato, sem limite fixo. |
| **RN04** | Nome do arquivo: `CPF_Imóvel_vN_AAAAMMDD`. |
| **RN05** | O Word é o modelo interno de geração; a via entregue é PDF somente leitura (abre, imprime, baixa, não edita). |
| **RN06** | Toda ação relevante gera registro de auditoria: autor, data/hora e o que mudou. |
| **RN10** | Exclusão lógica preserva histórico permanentemente. |

#### 7.4.3.5 Requisitos Atendidos

| Requisito | Como é atendido |
|---|---|
| EU-01 | Consome o cadastro de inquilinos já existente, sem redigitar |
| EU-02 | Permite N locadores no mesmo contrato |
| EU-03 | Gera o contrato e entrega o PDF imutável |
| EU-07 | A via fica disponível ao Inquilino, em leitura |

#### 7.4.3.6 Notas de Implementação

- **Geração:** `python-docx` preenche o modelo; a conversão para PDF ocorre no servidor. Em desenvolvimento o arquivo vai para `media/`; **em produção o PDF é gravado no PostgreSQL** (`BinaryField`), porque o sistema de arquivos do Render é efêmero e o `hash_sha256` precisa continuar válido após cada deploy.
- **Imutabilidade:** garantida no **registro**, não só no arquivo. A `view` de edição não existe para contrato gerado; qualquer `UPDATE` é bloqueado no serviço.
- **Integridade:** `hash_sha256` do PDF gravado em `DocumentoGerado` — permite provar que a via entregue é a gerada.
- **Versionamento:** `Contrato.versao_atual` incrementa a cada geração; `DocumentoGerado` guarda todas as versões.
- **CSRF:** todo formulário do fluxo usa `{% csrf_token %}`; requisições sem token são rejeitadas.
- **Transação:** geração e persistência ocorrem em uma única transação — falha não deixa contrato órfão.
- **Permissão:** verificada no backend por perfil, não apenas pelo ocultamento do botão.

---

### 7.4.4 CU-02 — CONCEDER / REVOGAR ACESSO DE USUÁRIO

#### 7.4.4.1 Identificação do Caso de Uso

| Campo | Conteúdo |
|---|---|
| **Nome do caso de uso** | Conceder / Revogar Acesso de Usuário |
| **Identificador** | CU-02 |
| **Descrição** | O Gestor identifica a necessidade de acesso (novo usuário, troca de perfil ou desligamento) e **registra uma solicitação**. O **Suporte Técnico** analisa e executa a concessão ou a revogação. O sistema registra quem solicitou, quem executou, qual perfil foi concedido e por quanto tempo. O Gestor **não** altera permissões diretamente. |
| **Sumário** | O Gestor solicita; o Suporte Técnico executa; o sistema audita. |
| **Ator primário** | Suporte Técnico (executor) |
| **Atores secundários** | Gestor (solicitante); Operacional e Inquilino (afetados pela concessão/revogação) |
| **Resultado desejado** | Acesso concedido ou revogado, com trilha completa: quem pediu, quem executou, qual perfil, qual prazo. |
| **Objetivos do usuário** | Garantir que só pessoas autorizadas operem cadastros e contratos; poder revogar imediatamente em caso de desligamento; ter prova de quem autorizou o quê. |
| **Participantes / Papéis** | Gestor (solicita e aprova a necessidade); Suporte Técnico (executa); o usuário-alvo (recebe ou perde o acesso). |
| **Dependências** | CU de autenticação (login); cadastro prévio do usuário-alvo; perfis definidos (Gestor, Operacional, Suporte Técnico, Inquilino). |
| **Pré-condições** | 1. Gestor autenticado para registrar a solicitação. 2. Suporte Técnico autenticado para executar. 3. Solicitação registrada e identificável. 4. Usuário-alvo existente (ou dados para criá-lo). |
| **Pós-condições** | 1. Acesso concedido ou revogado no sistema. 2. Registro de auditoria com solicitante, executor, perfil e prazo. 3. Usuário-alvo notificado (quando aplicável). 4. Solicitação encerrada com status final. |

#### 7.4.4.2 Fluxo Principal (Fluxo de Trabalho)

**Parte 1 — Solicitação (Gestor)**

1. O Gestor acessa a **tela de login** e informa e-mail e senha.
2. O sistema autentica, identifica o perfil **Gestor** e redireciona ao Painel Principal.
3. O Gestor acessa **Usuários → Solicitar acesso**.
4. O Gestor seleciona o usuário-alvo (ou informa os dados para criá-lo).
5. O Gestor indica a **ação** (conceder ou revogar), o **perfil** desejado e o **prazo** (para o Operacional, prazo obrigatório).
6. O Gestor registra a justificativa e confirma.
7. O sistema grava a solicitação com status **Pendente** e registra o evento na auditoria (RN06, RN08).
8. O sistema encerra a sessão de solicitação e informa o protocolo.

**Parte 2 — Execução (Suporte Técnico)**

9. O Suporte Técnico acessa a **tela de login** e informa e-mail e senha.
10. O sistema autentica, identifica o perfil **Suporte Técnico** e redireciona à **Administração Técnica**.
11. O Suporte Técnico acessa **Usuários → Solicitações pendentes**.
12. O sistema lista as solicitações com solicitante, usuário-alvo, ação, perfil e prazo.
13. O Suporte Técnico seleciona a solicitação e confere os dados.
14. O Suporte Técnico confirma a execução.
15. O sistema aplica a concessão ou a revogação (RN08, RN09).
16. O sistema registra na auditoria: **solicitante, executor, perfil concedido, prazo e data/hora** (RN06, RN08).
17. O sistema marca a solicitação como **Concluída** e notifica o solicitante.
18. O caso de uso termina.

#### 7.4.4.3 Fluxos Alternativos (Cenários)

| Código | Situação | Comportamento |
|---|---|---|
| **A1** | Gestor tenta conceder acesso diretamente | O sistema **não** oferece a ação de concessão ao perfil Gestor; acesso direto à URL é bloqueado no backend e a tentativa é registrada (RN07) |
| **A2** | Suporte Técnico tenta criar, editar ou excluir contrato de negócio | O sistema bloqueia; o perfil não tem permissão sobre contrato de negócio (RN02) |
| **A3** | Solicitação sem justificativa | O sistema recusa o registro e retorna ao passo 6 |
| **A4** | Ação "conceder" para usuário que já possui o perfil | O sistema informa a duplicidade e encerra a solicitação como "sem efeito" |
| **A5** | Ação "revogar" para usuário sem o perfil | O sistema informa e encerra como "sem efeito" |
| **A6** | Prazo expirado antes da execução | O sistema marca a solicitação como **Expirada** e exige nova solicitação |
| **A7** | Suporte Técnico recusa a execução | O sistema exige justificativa e marca como **Recusada**, registrando o motivo |
| **A8** | Revogação imediata por desligamento | O Suporte Técnico executa a revogação sem prazo; a sessão ativa do usuário é invalidada |
| **A9** | Credenciais inválidas ou conta inativa no login | Bloqueio com mensagem genérica; evento registrado (A1/A2 do login) |

#### 7.4.4.4 Regras de Negócio

| ID | Regra |
|---|---|
| **RN02** | Visibilidade por vínculo: o Suporte Técnico não acessa contrato de negócio. |
| **RN06** | Toda ação relevante gera registro de auditoria. |
| **RN07** | O Gestor **não** concede nem revoga acesso diretamente — apenas registra a solicitação. |
| **RN08** | A concessão/revogação registra solicitante, executor, perfil concedido e prazo. |
| **RN09** | O acesso do Operacional é concedido por período determinado e revogável a qualquer momento. |
| **RN10** | Exclusão lógica preserva histórico permanentemente. |

#### 7.4.4.5 Requisitos Atendidos

| Requisito | Como é atendido |
|---|---|
| EU-05 | Gestor solicita; Suporte Técnico executa; registro completo |
| EU-06 | Histórico de eventos de acesso auditáveis |
| EU-08 | Suporte Técnico atua sobre usuários sem tocar em contrato de negócio |

#### 7.4.4.6 Notas de Implementação

- **Dois perfis, duas sessões:** a solicitação e a execução são feitas por usuários distintos. O sistema não permite que o mesmo usuário seja solicitante e executor da mesma solicitação.
- **Permissão no backend:** o perfil é verificado na view e no serviço; ocultar o botão não é controle de acesso.
- **`SolicitacaoAcesso`** guarda `solicitante`, `executor`, `acao`, `perfil_solicitado`, `prazo_dias`, `status` e `criado_em`.
- **Prazo:** `prazo_dias` é obrigatório para o perfil Operacional (RN09); revogação é imediata.
- **Auditoria:** `LogAuditoria` é somente inserção; nenhum perfil altera ou apaga o registro.
- **CSRF e sessão:** formulários com `{% csrf_token %}`; revogação invalida a sessão ativa do usuário-alvo.
- **Notificação:** o sistema informa o solicitante ao concluir; o canal (tela/e-mail) fica para a etapa de implementação.

---

### 7.4.5 RESUMO COMPARATIVO

| Item | CU-01 | CU-02 |
|---|---|---|
| Ator primário | Gestor | Suporte Técnico |
| Ator secundário | Operacional, Inquilino | Gestor, Operacional, Inquilino |
| Login prévio | Gestor / Operacional | Gestor (solicita) + Suporte Técnico (executa) |
| Estórias cobertas | EU-01, EU-02, EU-03, EU-07 | EU-05, EU-06, EU-08 |
| Regras centrais | RN01, RN03, RN04, RN05 | RN07, RN08, RN09 |
| Resultado | Contrato imutável em PDF | Acesso concedido/revogado com trilha |

---

# 8. DIAGRAMA DE CLASSES DE DOMÍNIO

> **Detalhamento:** o diagrama de domínio abaixo é o nível conceitual. O **diagrama de implementação** (modelos Django, tipos, constraints, índices, serviços e ordem das migrações).

## 8.1 Classes

```mermaid
classDiagram
  class Usuario {
    +int id
    +string nome
    +string email
    +string senha_hash
    +Perfil perfil
    +bool ativo
  }
  class Inquilino {
    +int id
    +string nome
    +string cpf
    +string endereco
    +string contato
    +bool excluido_logicamente
  }
  class Locador {
    +int id
    +string nome
    +string cpf_cnpj
    +string endereco
    +string contato
  }
  class Imovel {
    +int id
    +string endereco
    +string tipo
    +string matricula
  }
  class Contrato {
    +int id
    +string numero
    +date vigencia_inicio
    +date vigencia_fim
    +decimal valor
    +string status
    +int versao_atual
    +datetime criado_em
  }
  class ContratoParte {
    +int id
    +string tipo_parte
  }
  class DocumentoGerado {
    +int id
    +int versao
    +string nome_arquivo
    +string hash_sha256
    +string caminho_pdf
    +datetime gerado_em
  }
  class SolicitacaoAcesso {
    +int id
    +string acao
    +string perfil_solicitado
    +int prazo_dias
    +string status
    +datetime criado_em
  }
  class LogAuditoria {
    +int id
    +string evento
    +string entidade
    +int entidade_id
    +string detalhe
    +datetime criado_em
  }

  Usuario "1" --> "0..*" Contrato : gera
  Imovel "1" --> "0..*" Contrato : objeto
  Contrato "1" --> "0..*" DocumentoGerado : possui
  Contrato "1" *-- "1..*" ContratoParte
  ContratoParte "0..*" --> "1" Inquilino : parte
  ContratoParte "0..*" --> "1" Locador : parte
  Usuario "1" --> "0..*" SolicitacaoAcesso : solicita
  Usuario "1" --> "0..*" SolicitacaoAcesso : executa
  Usuario "1" --> "0..*" LogAuditoria : produz
```

## 8.2 Descrição das relações

| Relação | Cardinalidade | Regra |
|---|---|---|
| `Imovel` — `Contrato` | 1 : N | Um imóvel pode ter vários contratos ao longo do tempo |
| `Contrato` — `ContratoParte` | 1 : 1..N | Todo contrato tem ao menos uma parte |
| `ContratoParte` — `Inquilino` / `Locador` | N : 1 | Resolve o N:N de múltiplos locadores e inquilinos |
| `Contrato` — `DocumentoGerado` | 1 : N | Cada geração cria uma versão; a anterior é preservada |
| `Usuario` — `SolicitacaoAcesso` | 1 : N (2 papéis) | Um usuário solicita; outro executa |
| `Usuario` — `LogAuditoria` | 1 : N | Toda ação relevante gera registro |

## 8.3 Decisões de modelagem

- **`ContratoParte`** existe porque o contrato precisa de N locadores e N inquilinos sem duplicar o contrato — é a correção da limitação "1 locador por contrato" do legado.
- **`DocumentoGerado`** guarda `versao` e `hash_sha256`: a imutabilidade não depende do PDF, depende do registro. O hash prova que o arquivo entregue é o que foi gerado.
- **`LogAuditoria`** é somente inserção — nenhum perfil altera ou apaga.
- **Exclusão lógica**: `excluido_logicamente` em vez de `DELETE`, para preservar histórico.

## 8.4 DIAGRAMA DE CLASSES — DOMÍNIO E IMPLEMENTAÇÃO

### 8.4.1 VISÃO GERAL

#### 8.4.1.1 Dois níveis, dois propósitos

| Nível | Pergunta que responde | Serve para | Onde está |
|---|---|---|---|
| **Domínio** | Quais objetos existem no negócio e como se relacionam? | Validar o entendimento com o cliente | §2 |
| **Implementação** | Como isso vira tabela, campo, constraint e serviço? | Guiar a codificação | §3 a §6 |

Sommerville separa *system modeling* (cap. 5) de *design and implementation* (cap. 7) exatamente por isso: o modelo de domínio não deve carregar detalhes de Django, e o modelo de implementação não deve inventar conceitos que o cliente não reconhece.

**Regra prática adotada:** se um conceito não aparece no diagrama de domínio, ele não pode aparecer no de implementação sem justificativa escrita.

#### 8.4.1.2 O que mudou em relação à §8 do documento de requisitos

A §8 apresenta o domínio em nível conceitual. Aqui ele é **refinado**: tipos, nulabilidade, unicidade, constraints, índices e a camada de serviços que aplica as regras de negócio.

---

### 8.4.2 DIAGRAMA DE DOMÍNIO

#### 8.4.2.1 Diagrama

```mermaid
classDiagram
    class Usuario {
        +nome
        +email
        +perfil
        +ativo
        +autenticar()
        +verificarPermissao(acao)
    }
    class Inquilino {
        +nome
        +cpf
        +endereco
        +contato
        +ativo
    }
    class Locador {
        +nome
        +cpfCnpj
        +endereco
        +contato
    }
    class Imovel {
        +endereco
        +tipo
        +matricula
    }
    class Contrato {
        +numero
        +vigenciaInicio
        +vigenciaFim
        +valor
        +status
        +versaoAtual
        +imutavel
        +gerarNovaVersao()
    }
    class ContratoParte {
        +tipoParte
    }
    class DocumentoGerado {
        +versao
        +nomeArquivo
        +hash
        +conteudo
        +geradoEm
        +verificarIntegridade()
    }
    class SolicitacaoAcesso {
        +acao
        +perfilSolicitado
        +prazoDias
        +status
        +solicitar()
        +executar(executor)
        +recusar(motivo)
    }
    class LogAuditoria {
        +evento
        +entidade
        +entidadeId
        +detalhe
        +criadoEm
    }

    Usuario "1" --> "0..*" Contrato : gera
    Imovel "1" --> "0..*" Contrato : é objeto de
    Contrato "1" *-- "1..*" ContratoParte : compõe
    ContratoParte "0..*" --> "0..1" Inquilino : inquilino
    ContratoParte "0..*" --> "0..1" Locador : locador
    Contrato "1" --> "1..*" DocumentoGerado : versões
    Usuario "1" --> "0..*" SolicitacaoAcesso : solicita
    Usuario "1" --> "0..*" SolicitacaoAcesso : executa
    Usuario "1" --> "0..*" LogAuditoria : produz
```

#### 8.4.2.2 Classes e responsabilidades

| Classe | Responsabilidade única | O que **não** é dela |
|---|---|---|
| `Usuario` | Identidade, perfil e permissão | Guardar dados de inquilino |
| `Inquilino` | Pessoa que ocupa o imóvel | Ser usuário do sistema (são coisas distintas) |
| `Locador` | Pessoa que cede o imóvel | Emitir contrato |
| `Imovel` | O bem locado | Guardar valor do contrato |
| `Contrato` | O acordo: vigência, valor, status, versão | Gerar arquivo |
| `ContratoParte` | O vínculo entre contrato e uma pessoa | Existir sem contrato |
| `DocumentoGerado` | O arquivo produzido, sua versão e integridade | Decidir quando gerar |
| `SolicitacaoAcesso` | O pedido e sua execução | Autenticar |
| `LogAuditoria` | O registro do que aconteceu | Ser editado ou apagado |

#### 8.4.2.3 Por que `ContratoParte` existe

O legado aceitava **um locador por contrato**. A correção é o vínculo N:N com atributo (`tipoParte`), em vez de duas FKs diretas em `Contrato`.

| Alternativa descartada | Por que não |
|---|---|
| `Contrato.locador` + `Contrato.inquilino` (FKs diretas) | Volta ao problema do legado: um locador só |
| Duas tabelas (`ContratoLocador`, `ContratoInquilino`) | Duplica a lógica de "quem são as partes" |
| **`ContratoParte` com `tipoParte`** ✅ | Uma tabela, um conceito, N partes de cada tipo |

#### 8.4.2.4 Por que `Inquilino` ≠ `Usuario`

O inquilino **não precisa** de login para o contrato existir. Ele ganha acesso depois, se solicitado. Misturar os dois obrigaria a criar usuário para toda parte — e o sistema passaria a ter contas que ninguém usa.

A ligação é opcional: `Usuario.inquilino_vinculado` (FK nula), preenchida só quando o acesso é concedido.

---

### 8.4.3 DIAGRAMA DE IMPLEMENTAÇÃO (DJANGO)

#### 8.4.3.1 Estrutura de apps

Um único app `core`, por decisão de simplicidade (Goodliffe). A separação acontece em **módulos internos**, não em apps:

```
core/
├── models/
│   ├── usuario.py        # Usuario (AbstractUser)
│   ├── pessoas.py        # Inquilino, Locador
│   ├── imovel.py         # Imovel
│   ├── contrato.py       # Contrato, ContratoParte, DocumentoGerado
│   ├── acesso.py         # SolicitacaoAcesso
│   └── auditoria.py      # LogAuditoria
├── services/
│   ├── geracao.py        # GeracaoContratoService
│   ├── acesso.py         # AcessoService
│   └── auditoria.py      # AuditoriaService
├── managers.py           # querysets por perfil
├── choices.py            # enums
└── admin.py
```

#### 8.4.3.2 Diagrama de classes Django

```mermaid
classDiagram
    class AbstractUser {
        <<abstract>>
        +username
        +password
        +email
        +is_active
    }
    class Usuario {
        +perfil: CharField choices
        +inquilino_vinculado: FK null
    }
    class TimeStampedModel {
        <<abstract>>
        +criado_em: DateTimeField
        +atualizado_em: DateTimeField
    }
    class SoftDeleteModel {
        <<abstract>>
        +excluido: BooleanField
        +excluido_em: DateTimeField null
        +delete() soft
    }
    class Inquilino {
        +nome: CharField(150)
        +cpf: CharField(14) unique
        +endereco: TextField
        +contato: CharField(60)
    }
    class Locador {
        +nome: CharField(150)
        +cpf_cnpj: CharField(18) unique
        +endereco: TextField
        +contato: CharField(60)
    }
    class Imovel {
        +endereco: TextField
        +tipo: CharField choices
        +matricula: CharField(40) unique
    }
    class Contrato {
        +numero: CharField(20) unique
        +imovel: FK
        +vigencia_inicio: DateField
        +vigencia_fim: DateField
        +valor: DecimalField(12,2)
        +status: CharField choices
        +versao_atual: PositiveInteger
        +imutavel: BooleanField
        +criado_por: FK
    }
    class ContratoParte {
        +contrato: FK
        +tipo_parte: CharField choices
        +inquilino: FK null
        +locador: FK null
    }
    class DocumentoGerado {
        +contrato: FK
        +versao: PositiveInteger
        +nome_arquivo: CharField(120)
        +hash_sha256: CharField(64)
        +conteudo: BinaryField
        +gerado_por: FK
    }
    class SolicitacaoAcesso {
        +solicitante: FK
        +alvo: FK
        +acao: CharField choices
        +perfil_solicitado: CharField choices
        +prazo_dias: PositiveInteger null
        +justificativa: TextField
        +status: CharField choices
        +executor: FK null
        +executado_em: DateTimeField null
    }
    class LogAuditoria {
        +usuario: FK null
        +evento: CharField(60)
        +entidade: CharField(60)
        +entidade_id: PositiveInteger
        +detalhe: JSONField
        +criado_em: DateTimeField
    }

    AbstractUser <|-- Usuario
    TimeStampedModel <|-- Inquilino
    TimeStampedModel <|-- Locador
    TimeStampedModel <|-- Imovel
    TimeStampedModel <|-- Contrato
    TimeStampedModel <|-- SolicitacaoAcesso
    SoftDeleteModel <|-- Inquilino
    SoftDeleteModel <|-- Locador
    SoftDeleteModel <|-- Imovel
    SoftDeleteModel <|-- Contrato

    Usuario --> Inquilino : inquilino_vinculado
    Contrato --> Imovel : imovel
    Contrato --> Usuario : criado_por
    ContratoParte --> Contrato : contrato
    ContratoParte --> Inquilino : inquilino
    ContratoParte --> Locador : locador
    DocumentoGerado --> Contrato : contrato
    DocumentoGerado --> Usuario : gerado_por
    SolicitacaoAcesso --> Usuario : solicitante
    SolicitacaoAcesso --> Usuario : alvo
    SolicitacaoAcesso --> Usuario : executor
    LogAuditoria --> Usuario : usuario
```

#### 8.4.3.3 Definição dos modelos

##### `Usuario` (substitui o `User` padrão)

| Campo | Tipo | Regra |
|---|---|---|
| `username` | `CharField(150)` | herdado; usado como e-mail de login |
| `email` | `EmailField` | `unique=True` |
| `perfil` | `CharField(20)` | `choices=Perfil`; obrigatório |
| `is_active` | `BooleanField` | herdado; usado na revogação de acesso |
| `inquilino_vinculado` | `FK(Inquilino, null=True)` | preenchido só para o perfil Inquilino |

```python
# core/models/usuario.py
class Usuario(AbstractUser):
    perfil = models.CharField(max_length=20, choices=Perfil.choices)
    inquilino_vinculado = models.ForeignKey(
        "core.Inquilino", null=True, blank=True,
        on_delete=models.PROTECT, related_name="usuarios",
    )
```

> **Decisão crítica:** `AUTH_USER_MODEL = "core.Usuario"` precisa estar definido **antes da primeira migração**. Trocar depois exige recriar o banco. Como o banco de desenvolvimento é criado no DBeaver, isso é barato hoje e caro amanhã.

##### `Inquilino`

| Campo | Tipo | Regra |
|---|---|---|
| `nome` | `CharField(150)` | obrigatório |
| `cpf` | `CharField(14)` | `unique=True`; validado (RN de unicidade) |
| `endereco` | `TextField` | obrigatório |
| `contato` | `CharField(60)` | telefone/e-mail |
| `excluido` | `BooleanField` | exclusão lógica (RN10) |
| `criado_em` / `atualizado_em` | `DateTimeField` | `auto_now_add` / `auto_now` |

##### `Locador`

| Campo | Tipo | Regra |
|---|---|---|
| `nome` | `CharField(150)` | obrigatório |
| `cpf_cnpj` | `CharField(18)` | `unique=True` |
| `endereco` | `TextField` | obrigatório |
| `contato` | `CharField(60)` | — |
| `excluido` | `BooleanField` | exclusão lógica |

##### `Imovel`

| Campo | Tipo | Regra |
|---|---|---|
| `endereco` | `TextField` | obrigatório |
| `tipo` | `CharField(20)` | `choices=TipoImovel` (residencial, comercial, galpão) |
| `matricula` | `CharField(40)` | `unique=True` |
| `excluido` | `BooleanField` | exclusão lógica |

##### `Contrato`

| Campo | Tipo | Regra |
|---|---|---|
| `numero` | `CharField(20)` | `unique=True`; gerado |
| `imovel` | `FK(Imovel)` | `on_delete=PROTECT` |
| `vigencia_inicio` | `DateField` | obrigatório |
| `vigencia_fim` | `DateField` | `> vigencia_inicio` |
| `valor` | `DecimalField(12,2)` | `>= 0` |
| `status` | `CharField(20)` | `choices=StatusContrato` |
| `versao_atual` | `PositiveIntegerField` | inicia em 1 |
| `imutavel` | `BooleanField` | vira `True` após a primeira geração (RN01) |
| `criado_por` | `FK(Usuario)` | `on_delete=PROTECT` |

```python
class Meta:
    constraints = [
        models.CheckConstraint(
            check=models.Q(vigencia_fim__gt=models.F("vigencia_inicio")),
            name="ck_contrato_vigencia_valida",
        ),
        models.CheckConstraint(
            check=models.Q(valor__gte=0),
            name="ck_contrato_valor_nao_negativo",
        ),
    ]
    indexes = [
        models.Index(fields=["status"]),
        models.Index(fields=["vigencia_fim"]),
        models.Index(fields=["imovel", "status"]),
    ]
```

##### `ContratoParte`

| Campo | Tipo | Regra |
|---|---|---|
| `contrato` | `FK(Contrato)` | `on_delete=CASCADE` |
| `tipo_parte` | `CharField(20)` | `choices=TipoParte` (locador / inquilino) |
| `inquilino` | `FK(Inquilino, null=True)` | preenchido se `tipo_parte = INQUILINO` |
| `locador` | `FK(Locador, null=True)` | preenchido se `tipo_parte = LOCADOR` |

```python
class Meta:
    constraints = [
        models.CheckConstraint(
            check=(
                models.Q(tipo_parte="INQUILINO", inquilino__isnull=False, locador__isnull=True)
                | models.Q(tipo_parte="LOCADOR", locador__isnull=False, inquilino__isnull=True)
            ),
            name="ck_parte_tipo_coerente",
        ),
        models.UniqueConstraint(
            fields=["contrato", "inquilino"], name="uq_parte_inquilino",
        ),
        models.UniqueConstraint(
            fields=["contrato", "locador"], name="uq_parte_locador",
        ),
    ]
```

> A constraint `ck_parte_tipo_coerente` é o que impede o erro silencioso de gravar um locador marcado como inquilino. Sem ela, o bug só apareceria no contrato impresso.

##### `DocumentoGerado`

| Campo | Tipo | Regra |
|---|---|---|
| `contrato` | `FK(Contrato)` | `on_delete=CASCADE` |
| `versao` | `PositiveIntegerField` | única por contrato |
| `nome_arquivo` | `CharField(120)` | `CPF_Imóvel_vN_AAAAMMDD` (RN04) |
| `hash_sha256` | `CharField(64)` | integridade |
| `conteudo` | `BinaryField` | **o PDF** — sobrevive ao disco efêmero |
| `gerado_por` | `FK(Usuario)` | `on_delete=PROTECT` |
| `gerado_em` | `DateTimeField` | `auto_now_add` |

```python
class Meta:
    constraints = [
        models.UniqueConstraint(fields=["contrato", "versao"], name="uq_doc_versao"),
    ]
```

> `BinaryField` só entra em produção por causa do filesystem efêmero do Render (ver `Ambientes_Desenvolvimento_e_Producao.md`, §3.5). Em desenvolvimento, o mesmo campo funciona — a diferença é que ali também existe `media/`.

##### `SolicitacaoAcesso`

| Campo | Tipo | Regra |
|---|---|---|
| `solicitante` | `FK(Usuario)` | perfil Gestor |
| `alvo` | `FK(Usuario)` | quem recebe/perde o acesso |
| `acao` | `CharField(10)` | `choices=AcaoAcesso` (conceder / revogar) |
| `perfil_solicitado` | `CharField(20)` | `choices=Perfil` |
| `prazo_dias` | `PositiveIntegerField(null=True)` | obrigatório para Operacional (RN09) |
| `justificativa` | `TextField` | obrigatório |
| `status` | `CharField(15)` | `choices=StatusSolicitacao` |
| `executor` | `FK(Usuario, null=True)` | Suporte Técnico |
| `executado_em` | `DateTimeField(null=True)` | — |

```python
class Meta:
    constraints = [
        models.CheckConstraint(
            check=~models.Q(solicitante=models.F("executor")),
            name="ck_solicitante_diferente_executor",
        ),
        models.CheckConstraint(
            check=(
                models.Q(perfil_solicitado="OPERACIONAL", prazo_dias__isnull=False)
                | ~models.Q(perfil_solicitado="OPERACIONAL")
            ),
            name="ck_prazo_obrigatorio_operacional",
        ),
    ]
    indexes = [models.Index(fields=["status", "criado_em"])]
```

##### `LogAuditoria`

| Campo | Tipo | Regra |
|---|---|---|
| `usuario` | `FK(Usuario, null=True)` | nulo para eventos de sistema |
| `evento` | `CharField(60)` | ex.: `CONTRATO_GERADO`, `ACESSO_CONCEDIDO` |
| `entidade` | `CharField(60)` | nome do modelo afetado |
| `entidade_id` | `PositiveIntegerField` | id do registro |
| `detalhe` | `JSONField` | payload do evento |
| `criado_em` | `DateTimeField` | `auto_now_add` |

```python
class LogAuditoria(models.Model):
    class Meta:
        ordering = ["-criado_em"]
        indexes = [models.Index(fields=["evento", "criado_em"])]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Log de auditoria é somente inserção.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Log de auditoria não pode ser apagado.")
```

#### 8.4.3.4 Enums (`choices.py`)

| Enum | Valores |
|---|---|
| `Perfil` | `GESTOR`, `OPERACIONAL`, `SUPORTE`, `INQUILINO` |
| `TipoParte` | `LOCADOR`, `INQUILINO` |
| `TipoImovel` | `RESIDENCIAL`, `COMERCIAL`, `GALPAO` |
| `StatusContrato` | `RASCUNHO`, `GERADO`, `VIGENTE`, `VENCIDO`, `ENCERRADO` |
| `AcaoAcesso` | `CONCEDER`, `REVOGAR` |
| `StatusSolicitacao` | `PENDENTE`, `CONCLUIDA`, `RECUSADA`, `EXPIRADA` |

---

### 8.4.4 ONDE CADA REGRA DE NEGÓCIO É GARANTIDA

Regra que só existe na tela não é regra — é sugestão. A tabela mostra a camada que **impede** a violação.

| RN | Regra | Camada que garante | Como |
|---|---|---|---|
| **RN01** | Contrato imutável | **Model + Service** | `Contrato.save()` recusa `UPDATE` quando `imutavel=True`; só o service cria nova versão |
| **RN02** | Visibilidade por vínculo | **Manager/QuerySet** | `Contrato.objects.para_usuario(user)` filtra por perfil |
| **RN03** | Múltiplas partes | **Model** | `ContratoParte` N:N com constraint de coerência |
| **RN04** | Nome do arquivo | **Service** | `GeracaoContratoService` monta `CPF_Imóvel_vN_AAAAMMDD` |
| **RN05** | Word interno, PDF entregue | **Service** | Conversão antes de persistir; só o PDF é armazenado |
| **RN06** | Auditoria | **Service** | `AuditoriaService.registrar()` em cada operação relevante |
| **RN07** | Gestor não concede acesso | **View + Service** | Permissão negada no backend; a ação não existe para o perfil |
| **RN08** | Registro de solicitante/executor | **Model** | Campos obrigatórios + constraint de executor ≠ solicitante |
| **RN09** | Prazo do Operacional | **Model** | `CheckConstraint` exige `prazo_dias` |
| **RN10** | Exclusão lógica | **Manager** | `objects` filtra `excluido=False`; `all_objects` para auditoria |

#### 8.4.4.1 O bloqueio da imutabilidade

```python
# core/models/contrato.py
def save(self, *args, **kwargs):
    if self.pk and self.__class__.objects.filter(pk=self.pk, imutavel=True).exists():
        raise ValidationError(
            "Contrato gerado é imutável. Gere uma nova versão (RN01)."
        )
    return super().save(*args, **kwargs)
```

Isso cobre `save()` direto, `admin` e shell. `QuerySet.update()` não passa por `save()` — por isso a camada de serviço é a única autorizada a escrever em `Contrato`, e o admin de contrato é somente leitura.

---

### 8.4.5 CAMADA DE SERVIÇOS

As regras que envolvem mais de um modelo vivem em serviços, não em models nem em views.

#### 8.4.5.1 `GeracaoContratoService`

| Método | Responsabilidade |
|---|---|
| `gerar(contrato, usuario) -> DocumentoGerado` | Valida partes, renderiza o Word, converte em PDF, calcula hash, persiste e audita |

```python
@transaction.atomic
def gerar(self, contrato, usuario):
    self._validar_partes(contrato)          # RN03
    docx = self._renderizar_word(contrato)  # RN05
    pdf = self._converter_pdf(docx)         # RN05
    versao = contrato.versao_atual
    doc = DocumentoGerado.objects.create(
        contrato=contrato,
        versao=versao,
        nome_arquivo=self._nome_arquivo(contrato, versao),  # RN04
        hash_sha256=hashlib.sha256(pdf).hexdigest(),
        conteudo=pdf,
        gerado_por=usuario,
    )
    contrato.imutavel = True
    contrato.status = StatusContrato.GERADO
    contrato.save()
    AuditoriaService.registrar(usuario, "CONTRATO_GERADO", contrato, {"versao": versao})
    return doc
```

#### 8.4.5.2 `AcessoService`

| Método | Responsabilidade |
|---|---|
| `solicitar(gestor, alvo, acao, perfil, prazo, justificativa)` | Cria a solicitação; **recusa** se quem chama não é Gestor (RN07) |
| `executar(solicitacao, suporte)` | Aplica a mudança, grava executor e data, audita (RN08) |
| `recusar(solicitacao, suporte, motivo)` | Encerra com status `RECUSADA` |

#### 8.4.5.3 `AuditoriaService`

| Método | Responsabilidade |
|---|---|
| `registrar(usuario, evento, entidade, detalhe)` | Insere em `LogAuditoria`; nunca atualiza nem apaga |

---

### 8.4.6 ORDEM DAS MIGRAÇÕES

A ordem importa: uma FK para tabela inexistente quebra a migração.

| # | Migração | Depende de |
|---|---|---|
| 1 | `Usuario` | — (precisa ser a primeira; `AUTH_USER_MODEL`) |
| 2 | `Inquilino`, `Locador`, `Imovel` | 1 |
| 3 | `Contrato` | 1, 2 |
| 4 | `ContratoParte` | 2, 3 |
| 5 | `DocumentoGerado` | 1, 3 |
| 6 | `SolicitacaoAcesso` | 1 |
| 7 | `LogAuditoria` | 1 |

```bash
docker compose exec web uv run python manage.py makemigrations core
docker compose exec web uv run python manage.py migrate
```

---

### 8.4.7 RASTREABILIDADE ESTÓRIA → MODELO

| Estória | Classes envolvidas |
|---|---|
| EU-01 Cadastro de inquilinos | `Inquilino` |
| EU-02 Múltiplos locadores | `Contrato`, `ContratoParte`, `Locador` |
| EU-03 Gerar contrato imutável | `Contrato`, `DocumentoGerado`, `GeracaoContratoService` |
| EU-04 Consultas | `Contrato` (índices de status e vigência) |
| EU-05 Solicitar/conceder acesso | `SolicitacaoAcesso`, `Usuario`, `AcessoService` |
| EU-06 Histórico | `LogAuditoria` |
| EU-07 Área do inquilino | `Usuario.inquilino_vinculado`, `ContratoParte` |
| EU-08 Administração técnica | `LogAuditoria`, `Usuario` |

---

### 8.4.8 DECISÕES DE MODELAGEM E JUSTIFICATIVA

| # | Decisão | Alternativa descartada | Por quê |
|---|---|---|---|
| 1 | `Usuario` customizado desde a primeira migração | `User` padrão + `Profile` | Evita a migração dolorosa depois; o perfil é central no RBAC |
| 2 | `ContratoParte` com `tipo_parte` | FKs diretas em `Contrato` | Corrige a limitação de 1 locador do legado |
| 3 | `Inquilino` separado de `Usuario` | Inquilino = usuário | Nem toda parte precisa de login |
| 4 | PDF em `BinaryField` | `FileField` em `media/` | Disco do Render é efêmero; o hash precisa continuar válido |
| 5 | `hash_sha256` no documento | Confiar no arquivo | Prova que a via entregue é a gerada |
| 6 | `LogAuditoria` somente inserção | Log em arquivo | Precisa ser consultável pelo Gestor (EU-06) |
| 7 | Exclusão lógica | `DELETE` | Histórico é requisito legal e de negócio |
| 8 | Serviços para operações compostas | Tudo no model | Transação e auditoria em um lugar só |
| 9 | App único `core` | 5 apps | MVP pequeno; separação por módulo basta (Goodliffe) |
| 10 | `PROTECT` em FKs de contrato | `CASCADE` | Apagar imóvel não pode apagar contrato |

---

# 9. VALIDAÇÃO DE REQUISITOS — REGRAS DE NEGÓCIO

| ID | Regra | Onde é validada | Caso de uso |
|---|---|---|---|
| **RN01** | Contrato gerado é imutável: ninguém edita o registro; correção gera nova versão | Backend (bloqueio de update) + UI (sem ação de editar) | CU-01 |
| **RN02** | Visibilidade por vínculo: Inquilino vê só as suas vias; Suporte não acessa contrato de negócio | Queryset filtrado por perfil | CU-01, CU-02 |
| **RN03** | Múltiplos locadores e inquilinos por contrato, sem limite fixo | Modelo N:N via `ContratoParte` | CU-01 |
| **RN04** | Nome do arquivo: `CPF_Imóvel_vN_AAAAMMDD` | Serviço de geração | CU-01 |
| **RN05** | Word é modelo interno; a via entregue é PDF somente leitura | Serviço de geração + download | CU-01 |
| **RN06** | Toda ação relevante gera registro de auditoria (autor, data/hora, o que mudou) | Middleware / serviço de log | CU-01, CU-02 |
| **RN07** | O Gestor **não** concede nem revoga acesso diretamente — apenas solicita | Backend (permissão negada) | CU-02 |
| **RN08** | Concessão/revogação registra solicitante, executor, perfil concedido e prazo | Serviço de acesso + auditoria | CU-02 |
| **RN09** | Acesso do Operacional é concedido por período determinado e revogável a qualquer momento | Modelo `SolicitacaoAcesso.prazo_dias` | CU-02 |
| **RN10** | Exclusão lógica preserva histórico permanentemente | Modelo (`excluido_logicamente`) | Todos |

## 9.1 Rastreabilidade requisito → caso de uso → tela → teste

| Requisito | Caso de uso | Tela | Verificação |
|---|---|---|---|
| EU-01 | CU-01 (pré-condição) | Cadastro de Partes | CPF duplicado é rejeitado |
| EU-02 | CU-01 | Novo Contrato | 3 locadores no mesmo contrato |
| EU-03 | CU-01 | Novo Contrato → Gerar PDF | PDF abre, imprime e não permite edição |
| EU-04 | — | Consultas | Filtro combinado retorna o contrato certo |
| EU-05 | CU-02 | Login + Administração Técnica | Gestor não consegue conceder direto |
| EU-06 | CU-01, CU-02 | Consultas + Histórico | Log mostra solicitante, executor e data |
| EU-07 | — | Área do Inquilino | Inquilino A não vê contrato de B |
| EU-08 | CU-02 | Administração Técnica | Suporte não abre contrato de negócio |

---

# 10. ARQUITETURA DA FASE 03 — DESENVOLVIMENTO E IMPLANTAÇÃO

## 10.1 Visão geral

A Fase 03 separa **dois ambientes** com o mesmo código:

| Ambiente | Onde roda | Como sobe | Para quê |
|---|---|---|---|
| **Desenvolvimento** | Docker local (Ubuntu Server LTS 24.04) | `docker compose up` | Construir, testar, iterar com hot-reload |
| **Produção (deploy)** | Render — runtime Python nativo, **sem Docker** | Build + Start command (procedimento convencional) | Validar com o usuário e apresentar |

O código é o mesmo; mudam a configuração (variáveis de ambiente), o servidor (`runserver` × Gunicorn), a política de estáticos e o **modo de publicação**: no desenvolvimento o empacotamento é por container; na produção é o deploy convencional do provedor — repositório, comando de build e comando de start.

## 10.2 Stack tecnológica e justificativa

| Camada | Escolha | Justificativa |
|---|---|---|
| Linguagem | **Python 3.13+** | Versão estável mais recente; 3.14 ainda não é release oficial |
| Gerenciador de pacotes | **uv** | Resolve e instala em segundos, lockfile determinístico (`uv.lock`), substitui pip + venv + pip-tools |
| Framework | **Django** (última LTS) | ORM, Auth, Admin, CSRF e migrações nativos — cobre o MVP sem dependências extras |
| Interface | **AdminLTE v4+** | Template administrativo responsivo, compatível com Django templates |
| Banco | **PostgreSQL** | Integridade relacional, índices, transações — requisito de "fonte única" |
| WSGI | **Gunicorn** | Servidor WSGI de produção; Django entrega `wsgi.py` |
| Segurança | **CSRF nativo + RBAC** | Middleware `CsrfViewMiddleware`; perfis Gestor/Operacional/Suporte/Inquilino |
| Container (dev) | **Ubuntu Server LTS (24.04)** | Base estável, suporte de 5 anos, repositórios previsíveis |
| Orquestração (dev) | **Docker + Docker Compose** | Ambiente reproduzível, isolamento de serviço, um comando para subir |
| Deploy (prod) | **Render — runtime Python** | Deploy convencional (build + start), sem Docker; PostgreSQL gerenciado |

## 10.3 Arquitetura de ambientes

| Dimensão | Desenvolvimento | Produção (deploy) |
|---|---|---|
| Onde roda | Docker Compose local | Render — Web Service (runtime Python) |
| Serviços | `web` + `db` (containers) | Web Service + **Render Postgres** (gerenciados) |
| Servidor | `runserver` (hot-reload) | **Gunicorn** (WSGI) |
| Banco | PostgreSQL em container | Render Postgres (gerenciado, gratuito por 30 dias) |
| Código | Volume montado (edição ao vivo) | Build a partir do repositório Git |
| Dependências | `uv sync` | `uv sync --frozen --no-dev` no build |
| Estáticos | Servidos pelo Django | `collectstatic` + **Whitenoise** |
| Config | `.env` local | Variáveis de ambiente do Render |
| `DEBUG` | `True` | `False` |
| Migrações | `entrypoint.sh` | Pre-Deploy: `uv run python manage.py migrate --noinput` |
| Dados | Descartáveis / seed | Persistentes no Render Postgres |
| Docker | ✅ sim | ❌ **não** — deploy convencional |

## 10.4 Banco de dados

### 10.4.1 Desenvolvimento — criado no DBeaver

O banco local é criado **manualmente no DBeaver** antes de subir os containers:

| Item | Valor |
|---|---|
| Banco | `couto_imoveis` |
| Usuário | definido no DBeaver |
| Senha | definida no DBeaver, replicada em `.env` |
| Codificação | UTF-8 |
| Timezone | `America/Fortaleza` |

O Django nunca cria o banco: ele aplica **migrações** sobre um banco existente.

### 10.4.2 Produção — Render Postgres

| Item | Valor |
|---|---|
| Serviço | Render Postgres (instância gratuita) |
| Versão | PostgreSQL 16 |
| Banco | `couto_imoveis` (criado pelo Render) |
| Credenciais | geradas pelo Render e expostas como `DATABASE_URL` |
| Conexão | variável de ambiente do Web Service — **nunca no código** |
| Expiração | **30 dias** (limite do plano gratuito) — coincide com a janela de testes |
| SSL | obrigatório (`sslmode=require`) |

O Django lê `DATABASE_URL` em produção e os campos `POSTGRES_*` em desenvolvimento. As **mesmas migrações** rodam nos dois bancos — não há SQL específico de ambiente.

> **Atenção ao prazo:** o Render Postgres gratuito é apagado ao fim de 30 dias. Antes do vencimento, exportar o dump (`pg_dump`) e recriar o banco — ou migrar para uma instância paga.

### 10.4.3 Armazenamento dos PDFs gerados

O Render usa **sistema de arquivos efêmero**: tudo gravado em `media/` desaparece a cada deploy ou reinício. Como o contrato é imutável e o `hash_sha256` precisa continuar válido, o PDF **não pode** depender do disco.

| Ambiente | Onde o PDF fica |
|---|---|
| Desenvolvimento | `media/` no volume do container (aceitável, é descartável) |
| Produção | **No PostgreSQL**, em campo binário (`BinaryField`), junto com `hash_sha256` e `versao` |

A escolha mantém a promessa da Fase 02: o documento e o registro vivem na **mesma fonte única**. Não há segundo provedor, não há bucket externo, e a via entregue sobrevive a qualquer redeploy. Contratos são pequenos (dezenas de KB), o que cabe com folga no banco gratuito.

## 10.5 Hospedagem — análise e decisão

| Critério | **Streamlit Cloud** | **PythonAnywhere (free)** | **Render + Render Postgres** | **Render + Neon** |
|---|---|---|---|---|
| Roda Django? | ❌ só apps Streamlit | ✅ | ✅ | ✅ |
| WSGI | ❌ | ✅ nativo | ✅ via Gunicorn | ✅ via Gunicorn |
| PostgreSQL | ⚠️ externo | ❌ free só tem MySQL | ✅ **gerenciado, 30 dias** | ✅ free, sem prazo |
| Deploy sem Docker | — | ✅ | ✅ runtime Python | ✅ runtime Python |
| Conexão a banco externo | — | ❌ bloqueada no free | — | — |
| Grátis | ✅ | ✅ limitado | ✅ 30 dias | ✅ |
| AdminLTE / estáticos | ❌ | ✅ | ✅ | ✅ |

**Streamlit** foi descartado: não é hospedagem, é um framework de apps de dados. O Streamlit Community Cloud só executa aplicações Streamlit — não roda Django, não roda WSGI e não serve AdminLTE.

**PythonAnywhere** foi descartado por duas restrições objetivas: no plano gratuito só há **MySQL** (PostgreSQL é recurso pago) e as contas gratuitas **não abrem conexão de saída para banco externo** — o acesso à internet é via proxy HTTP/HTTPS com whitelist, sem saída na porta 5432. Logo, nem o PostgreSQL da plataforma (free) nem um Neon/Supabase externo funcionam.

**Decisão: Utilizar — Render (runtime Python) + Render Postgres.**

| Por quê | |
|---|---|
| **Atende o stack** | Django + Gunicorn/WSGI + PostgreSQL gerenciado + estáticos |
| **Deploy convencional** | Build command + Start command, sem Docker — exatamente o procedimento pedido |
| **Gratuito** | Web Service gratuito e Render Postgres gratuito por **30 dias**, que é o prazo de teste |
| **Coerência** | O mesmo `uv.lock` do desenvolvimento reproduz as dependências na produção |
| **Um provedor só** | Banco e aplicação no mesmo painel; `DATABASE_URL` injetada automaticamente |

**Alternativa registrada:** Render + Neon, caso a validação precise passar dos 30 dias — o Neon não expira, mas acrescenta um segundo provedor.

## 10.6 Segurança

| Item | Implementação |
|---|---|
| CSRF | `django.middleware.csrf.CsrfViewMiddleware` ativo; `{% csrf_token %}` em todo formulário |
| Sessão | Cookies `HttpOnly`, `Secure` em produção |
| Senhas | Hash do Django (`PBKDF2`), nunca texto puro |
| `SECRET_KEY` | Variável de ambiente, nunca no código |
| `DEBUG` | `False` em produção |
| `ALLOWED_HOSTS` | Restrito ao domínio do provedor |
| Permissões | RBAC por perfil; verificação no backend, não só na tela |
| Auditoria | `LogAuditoria` somente inserção |
| HTTPS | Fornecido pelo provedor; `SECURE_SSL_REDIRECT` em produção |

## 10.7 Estrutura de diretórios prevista

```
Projeto-Couto-Imoveis/
├── couto_imoveis/            # projeto Django (settings, urls, wsgi, asgi)
├── core/                     # app principal (models, views, forms, services)
├── templates/                # AdminLTE + telas do projeto
├── static/                   # CSS/JS do AdminLTE
├── media/                    # PDFs gerados (fora do versionamento)
├── docs/                     # este documento + especificações
├── pyproject.toml            # dependências gerenciadas pelo uv
├── uv.lock                   # lockfile determinístico
├── .python-version           # fixa a versão do Python (3.13)
├── Dockerfile.dev            # desenvolvimento
├── docker-compose.yml        # desenvolvimento (web + db)
├── .env.example              # variáveis de ambiente
├── entrypoint.sh             # desenvolvimento (espera DB, migrate)
├── build.sh                  # produção: uv sync + collectstatic
└── render.yaml               # produção: blueprint (Web Service + Postgres)
```

> **Não existem `Dockerfile.prod` nem `docker-compose.prod.yml`.** A produção não usa container — usa o deploy convencional do Render.

## 10.8 Artefatos de infraestrutura — a gerar na etapa final

Conforme alinhado, **nada de infraestrutura é gerado nesta etapa**. A etapa final produz:

| Artefato | Ambiente | Conteúdo |
|---|---|---|
| `pyproject.toml` + `uv.lock` | ambos | Dependências: Django, psycopg, gunicorn, whitenoise, dj-database-url |
| `.python-version` | ambos | `3.13` |
| `Dockerfile.dev` | dev | Ubuntu LTS + Python + uv + `runserver` |
| `docker-compose.yml` | dev | `web` + `db`, volume de código, porta 8000 |
| `entrypoint.sh` | dev | Espera o banco, `uv run manage.py migrate`, sobe o servidor |
| `build.sh` | prod | Instala o uv, `uv sync --frozen --no-dev`, `collectstatic` |
| `render.yaml` | prod | Blueprint: Web Service + Render Postgres |
| `.env.example` | ambos | `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`, `POSTGRES_*` |

**Comandos do uv usados (não há `pip install` em nenhuma etapa):**

| Contexto | Comando | Papel |
|---|---|---|
| Desenvolvimento | `uv sync` | Cria `.venv` e instala a partir do `uv.lock` |
| Desenvolvimento | `uv add <pacote>` | Adiciona dependência e atualiza o lock |
| Produção (build) | `uv sync --frozen --no-dev` | Instala exatamente o lock, sem dependências de desenvolvimento |
| Execução | `uv run <cmd>` | Executa dentro do ambiente do projeto |

> O uv **não possui** o subcomando `install`. O equivalente é `uv sync` (instala o projeto e as dependências a partir do lock). A forma compatível com pip é `uv pip install`, usada apenas quando se quer o comportamento do pip.

## 10.9 Critérios de aceite da implantação

| # | Critério |
|---|---|
| 1 | `docker compose up` sobe `web` e `db` no desenvolvimento, sem intervenção manual |
| 2 | `uv sync` reproduz o ambiente exatamente a partir do `uv.lock` |
| 3 | Migrações aplicam no banco do DBeaver (dev) e no Render Postgres (prod) |
| 4 | Login funciona nos quatro perfis e redireciona corretamente |
| 5 | Contrato é gerado, vira PDF e **não** pode ser editado |
| 6 | Gestor não consegue conceder acesso direto (RN07) |
| 7 | Log de auditoria registra solicitação, concessão e revogação |
| 8 | Deploy no Render responde em HTTPS e mantém os dados após reinício |

## 10.10 Procedimento de deploy no Render (convencional)

| Etapa | Ação |
|---|---|
| 1 | Enviar o código para um repositório Git (GitHub) |
| 2 | No Render, criar **PostgreSQL** (plano free) e copiar a `DATABASE_URL` |
| 3 | Criar **Web Service** do tipo *Python*, conectado ao repositório |
| 4 | **Build Command:** `bash build.sh` |
| 5 | **Start Command:** `uv run gunicorn couto_imoveis.wsgi:application --bind 0.0.0.0:$PORT` |
| 6 | **Pre-Deploy Command:** `uv run python manage.py migrate --noinput` |
| 7 | Cadastrar as variáveis: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `DATABASE_URL` |
| 8 | Deploy → o Render executa build, migrações e sobe o Gunicorn |
| 9 | Criar o superusuário pelo Shell do Render: `uv run python manage.py createsuperuser` |
| 10 | Validar os 8 critérios da §10.9 |

**Conteúdo de `build.sh`:**

```bash
#!/usr/bin/env bash
set -o errexit

curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

uv sync --frozen --no-dev
uv run python manage.py collectstatic --noinput --clear
```

> O uv é instalado pelo script oficial — não por `pip`. As dependências do projeto vêm do `uv.lock` com `--frozen`, o que garante que produção e desenvolvimento usem exatamente as mesmas versões.

---

# 11. AMBIENTES — DESENVOLVIMENTO E PRODUÇÃO (DEMONSTRAÇÃO)

## 11.1 VISÃO GERAL

### 11.1.1 Por que dois ambientes

| Ambiente | Existe para | Quem usa | Pode quebrar? |
|---|---|---|---|
| **Desenvolvimento** | Construir, testar e corrigir | Aluno | **Sim** — é o lugar de errar |
| **Produção** | Testes iniciais e demonstração ao cliente | Aluno + Gestor da Couto Imóveis | **Não** — precisa estar de pé na hora da demo |

A separação não é burocracia. Sem ela, uma migração malfeita derruba a demonstração; e uma demonstração exige dados estáveis que o desenvolvimento destrói a cada teste.

### 11.1.2 Princípio: mesmo código, configurações diferentes

```
                    ┌──────────────────────┐
                    │   Repositório Git    │
                    │  (um único código)   │
                    └──────────┬───────────┘
                               │
              ┌────────────────┴────────────────┐
              │                                 │
     ┌────────▼─────────┐             ┌─────────▼──────────┐
     │  DESENVOLVIMENTO │             │     PRODUÇÃO       │
     │  Docker local    │             │  Render (deploy)   │
     │  web + db        │             │  Web Service + PG  │
     │  DEBUG=True      │             │  DEBUG=False       │
     │  runserver       │             │  Gunicorn          │
     │  dados voláteis  │             │  dados persistentes│
     └──────────────────┘             └────────────────────┘
```

O que muda entre os dois: **variáveis de ambiente**, **servidor**, **banco** e **onde o PDF é gravado**. O que **não** muda: models, views, templates, regras de negócio.

### 11.1.3 Comparativo direto

| Item | Desenvolvimento | Produção |
|---|---|---|
| Onde | Máquina local, Docker | Render (nuvem) |
| Como sobe | `docker compose up` | Push no Git → build automático |
| Servidor | `runserver` (hot-reload) | Gunicorn (WSGI) |
| Banco | PostgreSQL no container (criado no DBeaver) | Render Postgres (gerenciado) |
| Estáticos | Django serve | Whitenoise |
| PDF gerado | `media/` no volume | `BinaryField` no PostgreSQL |
| `DEBUG` | `True` | `False` |
| Dados | Descartáveis | Persistentes |
| Custo | R$ 0 | R$ 0 por 30 dias |

---

## 11.2 AMBIENTE DE DESENVOLVIMENTO (DOCKER)

### 11.2.1 Objetivo

Ambiente reproduzível, isolado e descartável. Serve para escrever código, rodar migrações, testar geração de PDF e corrigir — sem risco para a demonstração.

### 11.2.2 Topologia

| Serviço | Imagem | Papel | Porta |
|---|---|---|---|
| `web` | build de `Dockerfile.dev` (Ubuntu 24.04 LTS + Python 3.13 + uv) | Django `runserver` | `8000` |
| `db` | `postgres:16` | Banco de dados | `5432` (interna) |

Rede interna do Compose: `web` alcança `db` pelo nome do serviço (`db:5432`), nunca por `localhost`.

### 11.2.3 Volumes

| Volume | Monta | Por quê |
|---|---|---|
| `.:/app` | código do projeto | Hot-reload: salvar o arquivo reinicia o servidor |
| `media_dev:/app/media` | PDFs gerados | Não perde o PDF a cada restart do container |
| `pgdata:/var/lib/postgresql/data` | dados do PostgreSQL | Não perde o banco a cada `up` |

### 11.2.4 Variáveis de ambiente (`.env`)

| Variável | Valor em dev | Observação |
|---|---|---|
| `DEBUG` | `True` | Páginas de erro detalhadas |
| `SECRET_KEY` | chave local qualquer | Nunca reutilizar em produção |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | — |
| `POSTGRES_DB` | `couto_imoveis` | Igual ao criado no DBeaver |
| `POSTGRES_USER` | definido no DBeaver | — |
| `POSTGRES_PASSWORD` | definido no DBeaver | — |
| `POSTGRES_HOST` | `db` | Nome do serviço, não `localhost` |
| `POSTGRES_PORT` | `5432` | — |

O `.env` **não é versionado**. O repositório guarda apenas `.env.example`.

### 11.2.5 Fluxo de trabalho diário

| Passo | Comando |
|---|---|
| Subir tudo | `docker compose up` |
| Subir em background | `docker compose up -d` |
| Ver logs | `docker compose logs -f web` |
| Entrar no container | `docker compose exec web bash` |
| Adicionar dependência | `uv add <pacote>` (dentro do container) |
| Aplicar migrações | `docker compose exec web uv run python manage.py migrate` |
| Criar migração | `docker compose exec web uv run python manage.py makemigrations` |
| Shell do Django | `docker compose exec web uv run python manage.py shell` |
| Criar superusuário | `docker compose exec web uv run python manage.py createsuperuser` |
| Derrubar | `docker compose down` |
| Derrubar **e apagar dados** | `docker compose down -v` |

### 11.2.6 Dados de desenvolvimento

| Situação | Procedimento |
|---|---|
| Popular com dados de teste | `docker compose exec web uv run python manage.py seed_dev` |
| Resetar tudo | `docker compose down -v && docker compose up` |
| Recomeçar só o banco | `docker compose exec db psql -U <user> -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"` e depois `migrate` |

Dados de desenvolvimento são **fictícios por definição**. Nunca inserir CPF ou contrato real de cliente.

### 11.2.7 O que não fazer em desenvolvimento

- Não usar `DEBUG=False` para "testar produção" — o comportamento não é o mesmo.
- Não apontar o `.env` de dev para o banco de produção.
- Não commitar `.env`, `media/` ou `db.sqlite3`.
- Não rodar `down -v` sem saber que apaga o banco.

---

## 11.3 AMBIENTE DE PRODUÇÃO (RENDER) — TESTES E DEMONSTRAÇÃO

### 11.3.1 Objetivo

Ambiente público, estável e gratuito por 30 dias, para **testes iniciais** e **demonstração ao cliente**. Não é ambiente de carga nem de dados reais em escala — é ambiente de validação.

### 11.3.2 Topologia

| Serviço | Tipo | Plano | Papel |
|---|---|---|---|
| `couto-web` | Web Service (Python) | Free | Django + Gunicorn |
| `couto-db` | PostgreSQL 16 | Free (30 dias) | Banco de dados |

Sem Docker. O Render executa **build** e **start** a partir do repositório.

### 11.3.3 Configuração do serviço

| Campo | Valor |
|---|---|
| Runtime | Python |
| Build Command | `bash build.sh` |
| Start Command | `uv run gunicorn couto_imoveis.wsgi:application --bind 0.0.0.0:$PORT` |
| Pre-Deploy Command | `uv run python manage.py migrate --noinput` |
| Health Check Path | `/health/` |
| Auto-Deploy | Sim, na branch `main` |

**`build.sh`:**

```bash
#!/usr/bin/env bash
set -o errexit

curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

uv sync --frozen --no-dev
uv run python manage.py collectstatic --noinput --clear
```

### 11.3.4 Variáveis de ambiente

| Variável | Origem | Observação |
|---|---|---|
| `SECRET_KEY` | gerada no painel | Nunca no repositório |
| `DEBUG` | `False` | Obrigatório |
| `ALLOWED_HOSTS` | `couto-web.onrender.com` | Restrito ao domínio real |
| `DATABASE_URL` | injetada pelo Render Postgres | `sslmode=require` |
| `PYTHON_VERSION` | `3.13` | Fixa a versão do runtime |
| `CSRF_TRUSTED_ORIGINS` | `https://couto-web.onrender.com` | Necessário para POST em HTTPS |

### 11.3.5 Banco e mídia

| Item | Decisão |
|---|---|
| Banco | Render Postgres, criado no painel |
| Migrações | Pre-Deploy, automático a cada deploy |
| Superusuário | Criado uma vez pelo Shell do Render |
| PDFs gerados | **No PostgreSQL** (`BinaryField`) — o disco do Render é efêmero |
| Estáticos | `collectstatic` no build + Whitenoise |
| Backup | `pg_dump` manual antes do dia 25 (ver §7.2) |

### 11.3.6 Domínio, HTTPS e limites do plano free

| Item | Situação |
|---|---|
| URL | `https://couto-web.onrender.com` |
| HTTPS | Automático, certificado gerenciado |
| Domínio próprio | Não disponível no plano free |
| Hibernação | O serviço **dorme após ~15 min sem acesso** |
| Cold start | ~30–60 s para acordar |
| Banco | **Expira em 30 dias** |
| Disco | Efêmero (por isso o PDF vai para o banco) |

> **Consequência prática:** nunca abrir a demonstração com o serviço dormindo. Aquecer o ambiente 10 minutos antes (§6.1).

### 11.3.7 O que não fazer em produção

- Não rodar `migrate` manualmente sem necessidade — o Pre-Deploy já faz.
- Não usar o Shell para editar dados de contrato: contrato é imutável (RN01).
- Não subir com `DEBUG=True`.
- Não reutilizar a `SECRET_KEY` de desenvolvimento.
- Não inserir dados reais de inquilinos sem base legal (LGPD).

---

## 11.4 PROMOÇÃO ENTRE AMBIENTES

### 11.4.1 Fluxo de branches

```
main ─────●──────────────●──────────────●────►  (produção: deploy automático)
           \            /               /
            ●──●──●────●               /        (feature: desenvolvimento)
                         \            /
                          ●──●──●─────●          (correção: desenvolvimento)
```

| Branch | Ambiente | Deploy |
|---|---|---|
| `main` | Produção | Automático no push |
| `dev` / `feature/*` | Desenvolvimento | Nenhum |

### 11.4.2 Critérios para promover `dev` → `main`

| # | Critério |
|---|---|
| 1 | `docker compose up` sobe limpo, do zero |
| 2 | Migrações aplicam sem erro em banco vazio |
| 3 | Login funciona nos 4 perfis |
| 4 | Geração de contrato produz PDF que abre e não edita |
| 5 | Gestor **não** consegue conceder acesso direto (RN07) |
| 6 | Auditoria registra solicitação, concessão e revogação |
| 7 | Nenhum `print` de debug, nenhum `TODO` bloqueante |
| 8 | `.env` não está no commit |

### 11.4.3 Rollback

| Situação | Ação |
|---|---|
| Deploy quebrou a aplicação | Render → *Rollback* para o deploy anterior |
| Migração irreversível | Restaurar dump anterior (`pg_restore`) e reverter o código |
| Banco corrompido | Recriar o Render Postgres e restaurar o dump |

O rollback de código é imediato no painel. O rollback de dados depende de dump — por isso o backup da §7.2 não é opcional.

---

## 11.5 DADOS DE DEMONSTRAÇÃO

### 11.5.1 O que precisa existir para a demo funcionar

| Entidade | Quantidade | Por quê |
|---|---|---|
| Usuários | 4 (um por perfil) | Mostrar o redirecionamento e as permissões |
| Imóveis | 2 | Um para o contrato principal, outro para mostrar o seletor |
| Locadores | 2 | Provar múltiplos locadores (EU-02) |
| Inquilinos | 2 | Provar múltiplas partes |
| Contrato gerado | 1 | Mostrar o PDF imutável e o histórico |
| Solicitação de acesso | 1 pendente | Mostrar o fluxo Gestor → Suporte (CU-02) |

### 11.5.2 Contas de demonstração

Contas criadas por `seed_dev`, fictícias e exclusivas do ambiente local. Cada
linha existe para provar um comportamento: o Gestor decide, o Operacional
executa o dia a dia, o Suporte Técnico governa o acesso e o Inquilino apenas
lê a própria via.

| Perfil | Login | E-mail | Senha (dev) | Tela inicial |
|---|---|---|---|---|
| Gestor | `rogerio.silva` | `rogerio.silva@couto.demo` | `couto-demo-2026` | `/painel/` |
| Operacional | `ana.souza` | `ana.souza@couto.demo` | `couto-demo-2026` | `/painel/` |
| Suporte Técnico | `carlos.mendes` | `carlos.mendes@couto.demo` | `couto-demo-2026` | `/administracao/` |
| Inquilino | `maria.silva` | `maria.silva@couto.demo` | `couto-demo-2026` | `/meus-contratos/` |
| Django Admin | `admin` | `admin@demo.couto` | `admin-demo-2026` | `/admin/` |

**O que cada conta demonstra** — a proposta original da subseção, agora ligada
ao destino de cada perfil:

| Perfil | O que demonstrar |
|---|---|
| Gestor | Cadastro de partes, geração de contrato e solicitação de acesso |
| Operacional | Consulta e operação do dia a dia, sem administração |
| Suporte Técnico | Executar ou recusar a concessão de acesso e auditar |
| Inquilino | Ver só a própria via, em leitura, sem edição |
| Django Admin | Apoio técnico: usuários, perfis, contratos, documentos e logs |

- **Identificador de login:** o produto aceita **e-mail ou usuário** (por
  exemplo `rogerio.silva` ou `rogerio.silva@couto.demo`); o Django Admin também aceita os
  dois. O campo é o mesmo e a senha é sempre a da tabela.
- A conta `ana.lima@demo.couto` não está no seed: ela nasce da execução de uma
  solicitação de concessão (CU-02) e serve para mostrar o ciclo completo.
- Trocar senha: `uv run python manage.py changepassword <usuário>`. O seed é
  idempotente e não reativa contas revogadas.
- Referência operacional: `README.md` § *Acessos de desenvolvimento*.

#### 11.5.2.1 Acesso no ambiente de produção (deploy)

No Render **não existem contas de demonstração**. O acesso nasce dos mesmos
dois caminhos do mundo real:

| Caminho | Como |
|---|---|
| Superusuário técnico | Criado **uma vez** pelo Shell do Render com `uv run python manage.py createsuperuser` (§10.10). A senha não vai para o repositório nem para este documento |
| Usuários do produto | O Gestor registra a solicitação em **Usuários**; o Suporte Técnico executa. Conta inexistente nasce da própria solicitação, inativa; a execução gera a **senha temporária**, exibida uma única vez ao Suporte (RN07, RN08) |
| Credenciais e segredos | `SECRET_KEY`, `DATABASE_URL` e `ALLOWED_HOSTS` vivem nas variáveis de ambiente do serviço; nenhuma senha é versionada |

O primeiro acesso em produção é `/admin/` com o superusuário: a partir dele se
confere o estado das contas e o Gestor solicita os acessos restantes pelo fluxo
normal do CU-02.

### 11.5.3 Regra de dados fictícios

Todo dado de demonstração é **inventado**: nomes, CPF, endereços e valores. Nenhum dado real de inquilino da Couto Imóveis entra no ambiente de demonstração. Se o cliente quiser ver um contrato real, ele é gerado **na hora**, com dados que ele mesmo fornecer, e apagado depois.

---

## 11.6 ROTEIRO DE DEMONSTRAÇÃO AO CLIENTE

### 11.6.1 Preparação (D-1 e 10 minutos antes)

| Quando | O que fazer |
|---|---|
| D-1 | Rodar o seed de demonstração; conferir os 4 logins; gerar um contrato de teste |
| D-1 | Tirar um `pg_dump` de segurança |
| D-1 | Testar o PDF: abre, imprime, não edita |
| 10 min antes | Abrir a URL para acordar o serviço (cold start) |
| 5 min antes | Fazer login com cada perfil, um por um |
| 1 min antes | Deixar a aba do Gestor aberta no Painel |

### 11.6.2 Roteiro cronometrado (15 minutos)

| Tempo | O que mostrar | Estória | O que dizer |
|---|---|---|---|
| 0–2 min | **Login** com o Gestor | EU-05 | "Cada perfil entra e vê só o que pode ver." |
| 2–5 min | **Cadastro** de um inquilino novo | EU-01 | "Digita uma vez; o contrato reutiliza." |
| 5–9 min | **Novo Contrato**: imóvel → 2 locadores → 2 inquilinos → vigência | EU-02, EU-03 | "Dois locadores no mesmo contrato — o sistema antigo obrigava um contrato por locador." |
| 9–11 min | **Gerar PDF** e tentar editar | EU-03 | "Abre, imprime, baixa. Não edita. A correção gera uma versão nova e guarda a anterior." |
| 11–13 min | **Solicitar acesso** (Gestor) → **executar** (Suporte) | EU-05 | "O Gestor pede; o Suporte executa. Fica registrado quem pediu e quem liberou." |
| 13–14 min | **Histórico** | EU-06 | "Tudo com autor e data." |
| 14–15 min | **Login do Inquilino** | EU-07 | "O inquilino vê só a via dele, em leitura." |

### 11.6.3 Perguntas a fazer ao cliente

Baseadas em Greever — a decisão é compartilhada, não imposta:

| Pergunta | O que se quer descobrir |
|---|---|
| "O que você faria diferente nesse contrato?" | Se o fluxo real difere do modelado |
| "Falta algum dado que você digita hoje?" | Campos não previstos |
| "Esse PDF serve como via oficial?" | Validade jurídica na prática |
| "Quem mais precisa entrar no sistema?" | Perfis não mapeados |
| "O que te faria não usar isso?" | Barreira de adoção |

### 11.6.4 Plano B

| Falha | Contingência |
|---|---|
| Serviço dormiu | Abrir a URL 1 min antes e esperar o cold start |
| Banco expirou (30 dias) | Recriar o Postgres e restaurar o dump |
| Deploy quebrou | Rollback no painel para o deploy anterior |
| Internet da sala caiu | Roteiro em vídeo gravado + PDFs gerados de exemplo |
| Cliente pede algo fora do MVP | Anotar como próximo passo; **não** improvisar na demo |

---

## 11.7 OPERAÇÃO E MONITORAMENTO

### 11.7.1 Logs

| Onde | O que ver |
|---|---|
| Render → Logs | Requisições, erros 500, saída do Gunicorn |
| `LogAuditoria` (banco) | Quem fez o quê, quando |
| Django Admin | Usuários, perfis, solicitações |

### 11.7.2 Backup e a expiração dos 30 dias

O Render Postgres gratuito é **apagado ao fim de 30 dias**. Calendário obrigatório:

| Dia | Ação |
|---|---|
| Dia 1 | Criar o banco; anotar a data de expiração |
| Dia 20 | Primeiro `pg_dump` |
| Dia 25 | `pg_dump` final + guardar fora do Render |
| Dia 28 | Decidir: recriar (novo ciclo free) ou migrar para plano pago |
| Dia 30 | Banco é apagado |

```bash
pg_dump "$DATABASE_URL" --no-owner --format=custom --file=couto_$(date +%Y%m%d).dump
```

### 11.7.3 Custos

| Item | Custo |
|---|---|
| Render Web Service (free) | R$ 0 |
| Render Postgres (free, 30 dias) | R$ 0 |
| Domínio próprio | Não incluso no free |
| **Total na janela de teste** | **R$ 0** |

---

## 11.8 CRITÉRIOS DE ACEITE DOS AMBIENTES

| # | Critério | Ambiente |
|---|---|---|
| 1 | `docker compose up` sobe `web` e `db` do zero, sem passo manual | Dev |
| 2 | `uv sync` reproduz o ambiente a partir do `uv.lock` | Dev |
| 3 | Migrações aplicam em banco vazio | Ambos |
| 4 | Login redireciona corretamente nos 4 perfis | Ambos |
| 5 | Contrato gera PDF que abre, imprime e não edita | Ambos |
| 6 | Gestor não concede acesso direto (RN07) | Ambos |
| 7 | Auditoria registra solicitação, concessão e revogação | Ambos |
| 8 | PDF sobrevive a um redeploy | Prod |
| 9 | Deploy responde em HTTPS | Prod |
| 10 | Roteiro de 15 min roda sem falha | Prod |

---

## 11.9 RISCOS DOS AMBIENTES E MITIGAÇÃO

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| Serviço dormir durante a demo | Alta | Médio | Aquecer 10 min antes; plano B em vídeo |
| Banco expirar antes da entrega | Média | Alto | Calendário de backup (§7.2); decidir no dia 28 |
| Divergência dev × prod | Média | Alto | Mesmo `uv.lock`, mesmas migrações, `DEBUG` só muda configuração |
| PDF perdido no redeploy | Alta (se em disco) | Alto | PDF no `BinaryField` desde o início |
| Deploy quebrar às vésperas | Média | Alto | Promover só com os 8 critérios da §4.2; rollback no painel |
| Vazar `SECRET_KEY` | Baixa | Alto | `.env` fora do Git; variáveis no painel |
| Dado real em ambiente de demo | Baixa | Alto (LGPD) | Seed 100% fictício; contrato real só na hora e apagado depois |

---

# 12. LINKS — GITHUB E PROTÓTIPO EXECUTÁVEL

> Seção exigida pelo modelo de documento de requisitos: *link para o GitHub* e *link para o protótipo executável*. Endereços preenchidos em 04/12/2026, conforme a §10.8.

| Item | Endereço | Situação |
|---|---|---|
| Repositório GitHub | <https://github.com/rgsilva00/Projeto-Couto-Imoveis> | **Concluído** — branch `main`, 116 arquivos |
| Protótipo executável | <https://couto-imoveis-5p8j.onrender.com> | **Concluído** — deploy em 04/12/2026 (Render, plano free) |
| Ambiente de demonstração | <https://couto-imoveis-5p8j.onrender.com/login/> | **Concluído** — Web Service + Render Postgres 16 |

---

# 13. REFERÊNCIAS

GOODLIFFE, Pete. **Como ser um Programador Melhor**: um manual para programadores que se importam com código. São Paulo: Novatec/O'Reilly, 2019.

GREEVER, Tom. **Articulando Decisões de Design**: converse com os stakeholders, mantenha sua sanidade e crie a melhor experiência do usuário. 1. ed. São Paulo: Novatec/O'Reilly, 2021.

PRESSMAN, Roger S.; MAXIM, Bruce R. **Engenharia de Software**: uma abordagem profissional. 8. ed. Porto Alegre: AMGH, 2016.

SOMMERVILLE, Ian. **Engenharia de Software**. 9. ed. São Paulo: Pearson Prentice Hall, 2011.

UNIVERSIDADE FEDERAL DO RIO GRANDE DO NORTE. **Projeto — III Unidade**. Disciplina Engenharia de Software, 2026.2. Prof. Dr. Hertz Wilton de Castro Lins.