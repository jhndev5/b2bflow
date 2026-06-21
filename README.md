# Envio de WhatsApp via Supabase + Z-API

Script em Python que lê contatos cadastrados em uma tabela do Supabase e envia, via Z-API, a mensagem:

> Olá, `<nome>` tudo bem com você?

## Estrutura

```
.
├── main.py            # ponto de entrada: busca contatos e envia as mensagens
├── requirements.txt   # dependências
├── .env.example        # modelo das variáveis de ambiente
└── .gitignore
```

## 1. Criar a tabela no Supabase

No SQL Editor do seu projeto Supabase, rode:

```sql
create table pessoas (
  id bigint generated always as identity primary key,
  nome text not null,
  telefone text not null,
  criado_em timestamp with time zone default now()
);

alter table pessoas enable row level security;

insert into pessoas (nome, telefone) values
  ('Maria', '5511999990001'),
  ('João', '5511999990002'),
  ('Ana', '5511999990003');

-- Libera leitura (SELECT) da tabela para a chave anon, usada pelo script
grant select on public.pessoas to anon;

create policy "Permitir leitura para anon"
on pessoas
for select
to anon
using (true);
```

**Importante:**
- O campo `telefone` deve estar no formato aceito pela Z-API: código do país + DDD + número, sem espaços, parênteses ou hífens (ex.: `5511999990001`).
- O `grant select` é necessário mesmo com a policy de RLS criada — sem ele, a leitura falha com o erro `permission denied for table pessoas (42501)`, pois GRANT (privilégio na tabela) e RLS Policy (filtro de linhas) são mecanismos independentes no Postgres.

## 2. Configurar variáveis de ambiente

Copie o arquivo de modelo e preencha com seus dados:

```bash
cp .env.example .env
```

| Variável | Onde encontrar |
|---|---|
| `SUPABASE_URL` | Painel do Supabase → Settings → API |
| `SUPABASE_KEY` | Painel do Supabase → Settings → API (anon ou service_role key) |
| `SUPABASE_TABLE` | Nome da tabela (padrão: `pessoas`) |
| `ZAPI_INSTANCE_ID` | Painel da Z-API → sua instância |
| `ZAPI_TOKEN` | Painel da Z-API → token da instância |
| `ZAPI_CLIENT_TOKEN` | Painel da Z-API → Conta → Token de segurança (a maioria das contas exige esse header; se o envio retornar erro 403, configure-o) |

Antes de rodar, conecte o WhatsApp na instância da Z-API escaneando o QR Code no painel (Configurações → Aparelhos conectados → Conectar um aparelho, no app do WhatsApp).

> Os números de exemplo no INSERT acima são fictícios. Para testar o envio de verdade, atualize ao menos um registro com um número de WhatsApp real antes de rodar o script:
> ```sql
> update pessoas set telefone = '55DDDNUMERO' where nome = 'Maria';
> ```

## 3. Instalar dependências

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 4. Rodar

```bash
python main.py
```

O script busca até 3 contatos na tabela configurada, monta a mensagem personalizada para cada um e envia via Z-API, registrando logs de sucesso ou erro no terminal.

## Tratamento de erros

- Variáveis de ambiente ausentes interrompem a execução com mensagem clara.
- Contatos com `nome` ou `telefone` vazios são ignorados (e contabilizados como falha).
- Falhas de rede ou resposta de erro da Z-API são capturadas por contato, sem interromper o envio para os demais.
- Ao final, é exibido um resumo: quantidade de envios com sucesso e com falha.