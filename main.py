"""Robô de contratos públicos - Portal da Transparência.

Exemplos:
    python main.py --exemplo
    python main.py --buscar-orgao "educação"
    python main.py --orgao 26000 --inicio 01/01/2026 --fim 31/03/2026
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from robo.config import RAIZ_PROJETO, Config
from robo.excecoes import BusinessException, SystemException
from robo.logs import configurar_log
from robo.planilha import gerar_planilha
from robo.tratamento import contratos_para_tabela

ARQUIVO_EXEMPLO = RAIZ_PROJETO / "dados" / "exemplo" / "contratos_exemplo.json"


def data_br(texto: str):
    try:
        return datetime.strptime(texto, "%d/%m/%Y").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"Data inválida: '{texto}'. Use DD/MM/AAAA.")


def ler_argumentos(argv=None):
    p = argparse.ArgumentParser(description="Coleta contratos do Portal da Transparência e gera uma planilha de análise.")
    p.add_argument("--orgao", help="Código SIAFI do órgão (ex.: 26000 = Ministério da Educação)")
    p.add_argument("--inicio", type=data_br, help="Início do período de vigência (DD/MM/AAAA)")
    p.add_argument("--fim", type=data_br, help="Fim do período de vigência (DD/MM/AAAA)")
    p.add_argument("--buscar-orgao", metavar="NOME", help="Lista órgãos cujo nome contém o texto, para descobrir o código")
    p.add_argument("--exemplo", action="store_true", help="Roda com dados fictícios locais, sem precisar de chave da API")
    args = p.parse_args(argv)

    if not args.exemplo and not args.buscar_orgao and not (args.orgao and args.inicio and args.fim):
        p.error("informe --orgao, --inicio e --fim (ou use --exemplo / --buscar-orgao)")
    return args


def main(argv=None) -> int:
    args = ler_argumentos(argv)
    config = Config()
    log = configurar_log(config.pasta_logs)
    inicio_execucao = time.perf_counter()

    try:
        if args.exemplo:
            log.info("Modo exemplo: usando dados FICTÍCIOS de %s", ARQUIVO_EXEMPLO.name)
            contratos = json.loads(ARQUIVO_EXEMPLO.read_text(encoding="utf-8"))
            parametros = {"Modo": "Exemplo (dados fictícios)"}
            nome_base = "contratos_exemplo"
        else:
            from robo.cliente_api import ClientePortalTransparencia
            cliente = ClientePortalTransparencia(config)

            if args.buscar_orgao:
                orgaos = cliente.buscar_orgaos(args.buscar_orgao)
                for o in orgaos:
                    print(f"{o.get('codigo')}  {o.get('descricao')}")
                log.info("%d órgão(s) encontrado(s).", len(orgaos))
                return 0

            log.info("Coletando contratos do órgão %s entre %s e %s",
                     args.orgao, args.inicio.strftime("%d/%m/%Y"), args.fim.strftime("%d/%m/%Y"))
            contratos = cliente.buscar_contratos(args.orgao, args.inicio, args.fim)
            parametros = {"Código do órgão": args.orgao,
                          "Período": f"{args.inicio:%d/%m/%Y} a {args.fim:%d/%m/%Y}"}
            nome_base = f"contratos_{args.orgao}_{args.inicio:%Y%m%d}_{args.fim:%Y%m%d}"

            # Guarda o dado bruto: permite reprocessar sem chamar a API de novo.
            bruto = config.pasta_saida / f"{nome_base}_bruto.json"
            bruto.parent.mkdir(parents=True, exist_ok=True)
            bruto.write_text(json.dumps(contratos, ensure_ascii=False, indent=2), encoding="utf-8")

        log.info("%d contratos recebidos. Tratando dados...", len(contratos))
        df = contratos_para_tabela(contratos)
        if df.empty:
            log.warning("Nenhum contrato encontrado para os parâmetros informados.")

        destino = config.pasta_saida / f"{nome_base}_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        gerar_planilha(df, destino, parametros)
        log.info("Planilha gerada: %s", destino)
        log.info("Concluído em %.1fs.", time.perf_counter() - inicio_execucao)
        return 0

    except BusinessException as erro:
        log.error("Erro de negócio: %s", erro)
        return 2
    except SystemException as erro:
        log.error("Erro de sistema: %s", erro)
        return 3
    except Exception:
        log.exception("Erro inesperado")
        return 1


if __name__ == "__main__":
    sys.exit(main())
