import os
import logging
from datetime import datetime

# --- CONFIGURAÇÃO ---
TARGET_DIRECTORY = "C:\\a"
PATH_LIMIT = 260
# --- FIM DA CONFIGURAÇÃO ---

def setup_logging():
    log_filename = f"Log-Renomeacao-Completa-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log"
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] - %(message)s', handlers=[logging.FileHandler(log_filename), logging.StreamHandler()])
    logging.info(f"Log será salvo em: {os.path.abspath(log_filename)}")

def triage_paths(directory):
    """
    Escaneia o diretório e separa os problemas em duas categorias:
    1. Diretórios cujo caminho é longo demais.
    2. Arquivos cujo caminho é longo, mas o diretório é aceitável.
    """
    long_file_paths = []
    long_dir_paths = set()

    scan_directory = f"\\\\?\\{os.path.abspath(directory)}"
    if not os.path.exists(scan_directory):
        logging.error(f"O diretório '{directory}' não foi encontrado.")
        return None, None

    logging.info(f"Fase de Análise: Escaneando '{directory}'...")
    for root, _, files in os.walk(scan_directory):
        for filename in files:
            full_path = os.path.join(root, filename)
            path_for_check = full_path.replace("\\\\?\\", "")
            dir_path = os.path.dirname(path_for_check)

            if len(dir_path) >= PATH_LIMIT - 12:
                long_dir_paths.add(dir_path)
            elif len(path_for_check) > PATH_LIMIT:
                long_file_paths.append(path_for_check)
                
    sorted_long_dir_paths = sorted(list(long_dir_paths), key=len, reverse=True)
    return sorted_long_dir_paths, long_file_paths

def process_long_dirs(dir_list_to_fix, file_list_to_update):
    """
    Fase 1: Processa interativamente a renomeação de diretórios longos.
    """
    logging.info("======================================================")
    logging.info("FASE 1: CORREÇÃO DE DIRETÓRIOS COM CAMINHO LONGO")
    logging.info("======================================================")
    logging.warning("Nesta fase, apenas os nomes das PASTAS serão alterados.")
    
    for long_dir in list(dir_list_to_fix):
        if not os.path.exists(f"\\\\?\\{long_dir}"):
            continue

        print("-" * 70)
        logging.info(f"Analisando o diretório problemático:")
        print(f"Caminho do Diretório: {long_dir}")
        print(f"Comprimento: {len(long_dir)}")
        
        parent_dir, old_folder_name = os.path.split(long_dir)
        suggested_name = old_folder_name[:30]

        print(f"\nA pasta '{old_folder_name}' torna o caminho muito longo.")
        print(f"Sugestão de novo nome: '{suggested_name}'")
        
        # --- LÓGICA DE INPUT MELHORADA ---
        try:
            user_input = input(f" >> Digite um novo nome, ENTER para aceitar a sugestão, ou 'p' para pular: ").strip()
            
            if not user_input:  # Usuário apertou ENTER
                new_name = suggested_name
                logging.info(f"Sugestão aceita: '{suggested_name}'")
            elif user_input.lower() == 'p': # Usuário digitou 'p' para pular
                logging.warning(f"Diretório '{old_folder_name}' ignorado pelo usuário.")
                continue
            else: # Usuário digitou um nome customizado
                new_name = user_input

        except KeyboardInterrupt:
            logging.warning("\nOperação interrompida pelo usuário.")
            return
        # --- FIM DA LÓGICA DE INPUT ---
            
        new_dir_path = os.path.join(parent_dir, new_name)

        if os.path.exists(f"\\\\?\\{new_dir_path}"):
            logging.error(f"FALHA: Um diretório chamado '{new_name}' já existe neste local. Pulando.")
            continue

        try:
            os.rename(f"\\\\?\\{long_dir}", f"\\\\?\\{new_dir_path}")
            logging.info(f"SUCESSO: Diretório renomeado para '{new_dir_path}'")
            
            dir_list_to_fix[:] = [p.replace(long_dir, new_dir_path, 1) for p in dir_list_to_fix]
            file_list_to_update[:] = [p.replace(long_dir, new_dir_path, 1) for p in file_list_to_update]

        except Exception as e:
            logging.error(f"FALHA ao renomear o diretório '{old_folder_name}'. Erro: {e}")

def process_long_files(file_list):
    """
    Fase 2: Processa a renomeação de arquivos com caminho longo.
    """
    logging.info("======================================================")
    logging.info("FASE 2: CORREÇÃO DE ARQUIVOS COM CAMINHO LONGO")
    logging.info("======================================================")
    
    rename_all = False
    renamed_count = 0
    
    def get_unique_filename(directory, base_name, extension):
        counter = 1
        new_filename = f"{base_name}{extension}"
        new_full_path = os.path.join(directory, new_filename)
        while os.path.exists(f"\\\\?\\{new_full_path}"):
            suffix = f"({counter})"
            cut_length = len(base_name) + len(suffix) - len(base_name)
            if cut_length > len(base_name): return None
            truncated_base = base_name[:-cut_length]
            new_filename = f"{truncated_base}{suffix}{extension}"
            new_full_path = os.path.join(directory, new_filename)
            counter += 1
        return new_filename

    for i, original_path in enumerate(file_list):
        print("-" * 70)
        logging.info(f"Processando arquivo {i + 1} de {len(file_list)}...")
        
        path_length = len(original_path)
        directory, old_filename = os.path.split(original_path)
        base_name, extension = os.path.splitext(old_filename)
        
        if path_length <= PATH_LIMIT:
            logging.info(f"Caminho '{original_path}' agora está OK. Pulando.")
            continue
            
        available_length = PATH_LIMIT - (len(directory) + 1 + len(extension))
        if available_length < 1:
            logging.error(f"Caminho do diretório '{directory}' ainda é muito longo. Pule este arquivo.")
            continue
        
        truncated_base_name = base_name[:available_length]
        new_filename = get_unique_filename(directory, truncated_base_name, extension)
        if new_filename is None:
            logging.error(f"Não foi possível gerar um nome único para '{original_path}'.")
            continue
        new_full_path = os.path.join(directory, new_filename)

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
                logging.warning("\nOperação interrompida."); break

        if choice == 't': rename_all = True
        if choice == 's' or choice == 't':
            try:
                os.rename(f"\\\\?\\{original_path}", f"\\\\?\\{new_full_path}")
                logging.info(f"SUCESSO: Arquivo renomeado para '{new_full_path}'")
                renamed_count += 1
            except Exception as e:
                logging.error(f"FALHA ao renomear o arquivo. Erro: {e}")
        elif choice == 'c':
            logging.warning("Operação cancelada pelo usuário."); break
        elif choice != 's' and choice != 't':
            logging.warning("Arquivo ignorado pelo usuário.")
    return renamed_count

def main():
    setup_logging()
    logging.info("======================================================")
    logging.info("  INICIANDO SCRIPT DE CORREÇÃO DE CAMINHOS (Pastas e Arquivos)")
    logging.info("======================================================")
    
    long_dirs, long_files = triage_paths(TARGET_DIRECTORY)
    
    if long_dirs is None and long_files is None: return
    
    if not long_dirs and not long_files:
        logging.info("Nenhum problema de caminho longo encontrado.")
        return

    if long_dirs:
        logging.warning(f"RELATÓRIO: {len(long_dirs)} diretórios com caminho muito longo encontrados.")
        try:
            proceed = input("Deseja iniciar a FASE 1 para corrigir os DIRETÓRIOS? (s/n): ").lower()
        except KeyboardInterrupt:
            logging.warning("\nOperação interrompida."); return
        if proceed == 's':
            process_long_dirs(long_dirs, long_files)
        else:
            logging.info("Fase 1 (Diretórios) pulada pelo usuário.")

    long_files = [f for f in long_files if len(f) > PATH_LIMIT]
    
    if long_files:
        logging.warning(f"RELATÓRIO: {len(long_files)} arquivos com caminho longo restantes para corrigir.")
        try:
            proceed = input("Deseja iniciar a FASE 2 para corrigir os ARQUIVOS? (s/n): ").lower()
        except KeyboardInterrupt:
            logging.warning("\nOperação interrompida."); return
        if proceed == 's':
            renamed_files_count = process_long_files(long_files)
            logging.info(f"Total de arquivos renomeados nesta sessão: {renamed_files_count}")
        else:
            logging.info("Fase 2 (Arquivos) pulada pelo usuário.")

    logging.info("======================================================")
    logging.info("PROCESSO CONCLUÍDO")
    logging.info("======================================================")

if __name__ == "__main__":
    main()
