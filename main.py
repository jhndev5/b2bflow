import logging
import os
import sys
from typing import Dict, List

import requests
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("envio-whatsapp")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_TABLE = os.getenv("SUPABASE_TABLE", "pessoas")

ZAPI_INSTANCE_ID = os.getenv("ZAPI_INSTANCE_ID")
ZAPI_TOKEN = os.getenv("ZAPI_TOKEN")
ZAPI_CLIENT_TOKEN = os.getenv("ZAPI_CLIENT_TOKEN")  # opcional (Client-Token de segurança)

MAX_CONTATOS = 3


def get_supabase_client() -> Client:
    """Cria e retorna o cliente do Supabase, validando as variaveis de ambiente."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise EnvironmentError(
            "SUPABASE_URL e SUPABASE_KEY precisam estar definidos no .env"
        )
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def fetch_contacts(client: Client, limit: int = MAX_CONTATOS) -> List[Dict]:
    """Busca ate o limit de contatos (nome, telefone) na tabela configurada."""
    logger.info("Buscando ate %s contato(s) na tabela '%s'...", limit, SUPABASE_TABLE)
    response = (
        client.table(SUPABASE_TABLE)
        .select("nome, telefone")
        .limit(limit)
        .execute()
    )
    contacts = response.data or []
    logger.info("%s contato(s) encontrado(s).", len(contacts))
    return contacts


def is_valid_phone(phone: str) -> bool:
    """Valida que o telefone contem so digitos e tem um tamanho plausivel (DDI+DDD+número)."""
    return phone.isdigit() and 10 <= len(phone) <= 15


def send_whatsapp_message(phone: str, message: str) -> bool:
    """Envia uma mensagem de texto via Z-API para o numero informado."""
    if not ZAPI_INSTANCE_ID or not ZAPI_TOKEN:
        raise EnvironmentError(
            "ZAPI_INSTANCE_ID e ZAPI_TOKEN precisam estar definidos no .env"
        )
    if not ZAPI_CLIENT_TOKEN:
        logger.warning(
            "ZAPI_CLIENT_TOKEN nao definido. A maioria das contas Z-API exige esse "
            "token de seguranca; se o envio falhar com 403, configure-o no .env."
        )
    if not is_valid_phone(phone):
        logger.error(
            "Telefone '%s' em formato invalido (use apenas digitos, DDI+DDD+numero, ex: 5511999999999).",
            phone,
        )
        return False

    url = f"https://api.z-api.io/instances/{ZAPI_INSTANCE_ID}/token/{ZAPI_TOKEN}/send-text"
    headers = {"Content-Type": "application/json"}
    if ZAPI_CLIENT_TOKEN:
        headers["Client-Token"] = ZAPI_CLIENT_TOKEN

    payload = {"phone": phone, "message": message}

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        logger.info("Mensagem enviada para %s. Resposta: %s", phone, resp.json())
        return True
    except requests.exceptions.RequestException as exc:
        logger.error("Falha ao enviar mensagem para %s: %s", phone, exc)
        return False


def main() -> None:
    try:
        supabase = get_supabase_client()
        contacts = fetch_contacts(supabase)
    except Exception as exc:
        logger.error("Erro ao buscar contatos no Supabase: %s", exc)
        sys.exit(1)

    if not contacts:
        logger.warning("Nenhum contato encontrado na tabela. Encerrando.")
        sys.exit(0)

    sucesso, falha = 0, 0
    for contact in contacts:
        nome = (contact.get("nome") or "").strip()
        telefone = (contact.get("telefone") or "").strip()

        if not nome or not telefone:
            logger.warning("Contato ignorado por dados incompletos: %s", contact)
            falha += 1
            continue

        mensagem = f"Olá, {nome} tudo bem com você?"
        if send_whatsapp_message(telefone, mensagem):
            sucesso += 1
        else:
            falha += 1

    logger.info("Concluido. Sucesso: %s | Falhas: %s", sucesso, falha)


if __name__ == "__main__":
    main()