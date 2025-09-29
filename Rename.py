import os
import logging
from datetime import datetime

# --- CONFIGURAÇÃO ---
TARGET_DIRECTORY = "C:\\a"  # O diretório para escanear
PATH_LIMIT = 260            # Limite de caracteres do Windows
# --- FIM DA CONFIGURAÇÃO ---

def setup_logging():
    """Configura o sistema de log para salvar em arquivo e mostrar na tela."""
    log_filename = f"Log-Renomeacao-Python-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log"
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] - %(message)s', handlers=[logging.FileHandler(log_filename), logging.StreamHandler()])
    logging.info(f"Log será salvo em: {os.path.abspath(log_filename)}")

def find_long_path_files(directory):
    """Encontra todos os arquivos no diretório que excedem o limite de caracteres."""
    long_path_files = []
    scan_directory = f"\\\\?\\{os.path.abspath(directory)}"
    if not os.path.exists(scan_directory):
        logging.error(f"O diretório '{directory}' não foi encontrado.")
        return None
    logging.info(f"Escaneando o diretório: {directory}")
    for root, _, files in os.walk(scan_directory):
        for filename in files:
            full_path = os.path.join(root, filename)
            path_for_check = full_path.replace("\\\\?\\", "")
            if len(path_for_check) > PATH_LIMIT:
                long_path_files.append(path_for_check)
    return long_path_files

def get_unique_filename(directory, base_name, extension):
    """
    Gera um nome de arquivo único verificando se já existe e adicionando um contador se necessário.
    """
    counter = 1
    # Cria o nome de arquivo inicial
    new_filename = f"{base_name}{extension}"
    # Constrói o caminho completo para verificação
    new_full_path = os.path.join(directory, new_filename)
    
    # Loop para encontrar um nome de arquivo que não exista
    while os.path.exists(f"\\\\?\\{new_full_path}"):
        # Formato do contador, ex: (1), (2)
        suffix = f"({counter})"
        
        # Calcula quanto do nome base precisa ser cortado para caber o sufixo
        cut_length = len(base_name) + len(suffix) - len(base_name)
        
        # Garante que não cortemos mais do que o nome base tem
        if cut_length > len(base_name):
             # Situação rara onde não há espaço nem para o contador. Retorna None.
            return None 

        # Trunca o nome base para abrir espaço para o contador
        truncated_base = base_name[:-cut_length]
        
        # Cria o novo nome de arquivo com o contador
        new_filename = f"{truncated_base}{suffix}{extension}"
        new_full_path = os.path.join(directory, new_filename)
        counter += 1
        
    return new_filename

def process_files(file_list):
    """Processa a lista de arquivos com caminho longo, pedindo a ação do usuário."""
    rename_all = False
    renamed_count = 0
    total_files = len(file_list)

    for i, original_path in enumerate(file_list):
        print("-" * 70)
        logging.info(f"Processando arquivo {i + 1} de {total_files}...")
        
        path_length = len(original_path)
        directory, old_filename = os.path.split(original_path)
        base_name, extension = os.path.splitext(old_filename)
        
        available_length = PATH_LIMIT - (len(directory) + 1 + len(extension))
        
        if available_length < 1:
            logging.error(f"Não é possível renomear, o caminho do diretório já é muito longo: {directory}")
            continue
            
        # Trunca o nome base inicial
        truncated_base_name = base_name[:available_length]

        # --- LÓGICA ANTI-COLISÃO ---
        # Usa a nova função para obter um nome de arquivo que seja garantidamente único
        new_filename = get_unique_filename(directory, truncated_base_name, extension)
        
        if new_filename is None:
            logging.error(f"Não foi possível gerar um nome único para '{original_path}' dentro do limite de caracteres.")
            continue

        new_full_path = os.path.join(directory, new_filename)
        # --- FIM DA LÓGICA ---

        print(f"\n[ARQUIVO ENCONTRADO]")
        print(f"Caminho Antigo : {original_path}")
        print(f"Nome Antigo    : {old_filename}")
        print(f"Comprimento    : {path_length} (Excede em {path_length - PATH_LIMIT} caracteres)")
        
        print(f"\n[SUGESTÃO DE RENOMEAÇÃO]")
        print(f"Novo Caminho   : {new_full_path}")
        print(f"Novo Nome      : {new_filename}")
        print(f"Novo Comprimento: {len(new_full_path)}\n")
        
        choice = ''
        if rename_all:
            choice = 't'
            logging.info("Opção 'Todos' ativa. Renomeando automaticamente.")
        else:
            try:
                choice = input("Deseja renomear? [S]im, [N]ão, [T]odos, [C]ancelar: ").lower()
            except KeyboardInterrupt:
                logging.warning("Operação interrompida pelo usuário.")
                break

        if choice == 't':
            rename_all = True

        if choice == 's' or choice == 't':
            path_with_prefix_old = f"\\\\?\\{original_path}"
            path_with_prefix_new = f"\\\\?\\{new_full_path}"
            try:
                os.rename(path_with_prefix_old, path_with_prefix_new)
                logging.info(f"SUCESSO: Arquivo renomeado para '{new_full_path}'")
                renamed_count += 1
            except Exception as e:
                logging.error(f"FALHA ao renomear o arquivo. Erro: {e}")
        elif choice == 'c':
            logging.warning("Operação cancelada pelo usuário.")
            break
        elif choice != 's' and choice != 't':
            logging.warning("Arquivo ignorado pelo usuário.")
            
    return renamed_count

def main():
    """Função principal do script."""
    setup_logging()
    logging.info("======================================================")
    logging.info("  INICIANDO SCRIPT DE CORREÇÃO DE CAMINHOS LONGOS (PYTHON)")
    logging.info("======================================================")
    files_to_process = find_long_path_files(TARGET_DIRECTORY)
    if files_to_process is None: return
    if not files_to_process:
        logging.info("Nenhum arquivo com caminho maior que 260 caracteres foi encontrado.")
        return
    logging.warning(f"RELATÓRIO: Foram encontrados {len(files_to_process)} arquivos com caminho longo.")
    try:
        proceed = input("Deseja iniciar o processo de renomeação interativa? (s/n): ").lower()
    except KeyboardInterrupt:
        logging.warning("\nOperação interrompida pelo usuário.")
        return
    if proceed == 's':
        renamed_files = process_files(files_to_process)
        print("-" * 70)
        logging.info("======================================================")
        logging.info("PROCESSO CONCLUÍDO")
        logging.info(f"Total de arquivos encontrados: {len(files_to_process)}")
        logging.info(f"Total de arquivos renomeados com sucesso: {renamed_files}")
        logging.info("======================================================")
    else:
        logging.info("Operação cancelada pelo usuário.")

if __name__ == "__main__":
    main()
