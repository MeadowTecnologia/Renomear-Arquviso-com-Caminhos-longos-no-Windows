import os
import logging
import math  # <--- CORREÇÃO: Importa o módulo matemático
from datetime import datetime

# --- CONFIGURAÇÃO ---
TARGET_DIRECTORY = "C:\\a"
PATH_LIMIT = 260
# --- FIM DA CONFIGURAÇÃO ---

def setup_logging():
    log_filename = f"Log-Renomeacao-Completa-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log"
    # Adicionado encoding='utf-8' para melhor suporte a caracteres especiais
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] - %(message)s', handlers=[logging.FileHandler(log_filename, 'w', 'utf-8'), logging.StreamHandler()])
    logging.info(f"Log será salvo em: {os.path.abspath(log_filename)}")

def get_directory_stats(directory):
    """
    Calcula o número total de arquivos, pastas e o tamanho total do diretório.
    """
    total_files = 0
    total_dirs = 0
    total_size = 0
    
    scan_directory = f"\\\\?\\{os.path.abspath(directory)}"
    logging.info("Calculando estatísticas do diretório...")

    for root, dirs, files in os.walk(scan_directory):
        total_files += len(files)
        total_dirs += len(dirs)
        for filename in files:
            try:
                full_path = os.path.join(root, filename)
                total_size += os.path.getsize(full_path)
            except OSError:
                continue
    
    if total_size == 0:
        return total_files, total_dirs, "0 B"
        
    size_name = ("B", "KB", "MB", "GB", "TB")
    # --- CORREÇÃO: Usa 'math' em vez de 'logging.math' ---
    i = int(math.floor(math.log(total_size, 1024)))
    p = math.pow(1024, i)
    s = round(total_size / p, 2)
    formatted_size = f"{s} {size_name[i]}"
    
    return total_files, total_dirs, formatted_size

def triage_paths(directory):
    long_file_paths = []
    long_dir_paths = set()
    scan_directory = f"\\\\?\\{os.path.abspath(directory)}"
    if not os.path.exists(scan_directory):
        logging.error(f"O diretório '{directory}' não foi encontrado."); return None, None
    logging.info(f"Fase de Análise: Escaneando '{directory}' por caminhos longos...")
    for root, _, files in os.walk(scan_directory):
        for filename in files:
            full_path = os.path.join(root, filename)
            path_for_check = full_path.replace("\\\\?\\", "")
            dir_path = os.path.dirname(path_for_check)
            if len(dir_path) >= PATH_LIMIT - 12: long_dir_paths.add(dir_path)
            elif len(path_for_check) > PATH_LIMIT: long_file_paths.append(path_for_check)
    return sorted(list(long_dir_paths), key=len, reverse=True), long_file_paths

def process_long_dirs(dir_list_to_fix, file_list_to_update):
    renamed_dirs_count = 0
    logging.info("======================================================")
    logging.info("FASE 1: CORREÇÃO DE DIRETÓRIOS COM CAMINHO LONGO")
    logging.info("======================================================")
    logging.warning("Nesta fase, apenas os nomes das PASTAS serão alterados.")
    for long_dir in list(dir_list_to_fix):
        if not os.path.exists(f"\\\\?\\{long_dir}"): continue
        print("-" * 70)
        logging.info(f"Analisando o diretório problemático:")
        print(f"Caminho do Diretório: {long_dir}\nComprimento: {len(long_dir)}")
        parent_dir, old_folder_name = os.path.split(long_dir)
        suggested_name = old_folder_name[:30]
        print(f"\nA pasta '{old_folder_name}' torna o caminho muito longo.")
        print(f"Sugestão de novo nome: '{suggested_name}'")
        try:
            user_input = input(f" >> Digite um novo nome, ENTER para aceitar a sugestão, ou 'p' para pular: ").strip()
            if not user_input:
                new_name = suggested_name
                logging.info(f"Sugestão aceita: '{suggested_name}'")
            elif user_input.lower() == 'p':
                logging.warning(f"Diretório '{old_folder_name}' ignorado."); continue
            else: new_name = user_input
        except KeyboardInterrupt:
            logging.warning("\nOperação interrompida."); return 0
        new_dir_path = os.path.join(parent_dir, new_name)
        if os.path.exists(f"\\\\?\\{new_dir_path}"):
            logging.error(f"FALHA: Um diretório chamado '{new_name}' já existe. Pulando."); continue
        try:
            os.rename(f"\\\\?\\{long_dir}", f"\\\\?\\{new_dir_path}")
            logging.info(f"SUCESSO: Diretório renomeado para '{new_dir_path}'")
            renamed_dirs_count += 1
            dir_list_to_fix[:] = [p.replace(long_dir, new_dir_path, 1) for p in dir_list_to_fix]
            file_list_to_update[:] = [p.replace(long_dir, new_dir_path, 1) for p in file_list_to_update]
        except Exception as e:
            logging.error(f"FALHA ao renomear o diretório '{old_folder_name}'. Erro: {e}")
    return renamed_dirs_count

def process_long_files(file_list):
    logging.info("======================================================")
    logging.info("FASE 2: CORREÇÃO DE ARQUIVOS COM CAMINHO LONGO")
    logging.info("======================================================")
    rename_all = False
    renamed_files_count = 0
    def get_unique_filename(directory, base_name, extension):
        counter = 1
        new_filename = f"{base_name}{extension}"
        new_full_path = os.path.join(directory, new_filename)
        while os.path.exists(f"\\\\?\\{new_full_path}"):
            suffix = f"({counter})"
            needed_space = len(suffix) - (len(base_name) - len(base_name.rstrip()))
            if len(base_name) - needed_space <= 0: return None
            truncated_base = base_name[:len(base_name) - needed_space]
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
            logging.info(f"Caminho '{original_path}' agora está OK. Pulando."); continue
        available_length = PATH_LIMIT - (len(directory) + 1 + len(extension))
        if available_length < 1:
            logging.error(f"Caminho do diretório '{directory}' ainda é muito longo. Pulando."); continue
        truncated_base_name = base_name[:available_length]
        new_filename = get_unique_filename(directory, truncated_base_name, extension)
        if new_filename is None:
            logging.error(f"Não foi possível gerar um nome único para '{original_path}'."); continue
        new_full_path = os.path.join(directory, new_filename)
        print(f"\n[ARQUIVO ENCONTRADO]\nCaminho Antigo : {original_path}\nNome Antigo    : {old_filename}\nComprimento    : {path_length} (Excede em {path_length - PATH_LIMIT} caracteres)")
        print(f"\n[SUGESTÃO DE RENOMEAÇÃO]\nNovo Caminho   : {new_full_path}\nNovo Nome      : {new_filename}\nNovo Comprimento: {len(new_full_path)}\n")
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
        if choice in ('s', 't'):
            try:
                os.rename(f"\\\\?\\{original_path}", f"\\\\?\\{new_full_path}")
                logging.info(f"SUCESSO: Arquivo renomeado para '{new_full_path}'")
                renamed_files_count += 1
            except Exception as e:
                logging.error(f"FALHA ao renomear o arquivo. Erro: {e}")
        elif choice == 'c':
            logging.warning("Operação cancelada pelo usuário."); break
        else:
            logging.warning("Arquivo ignorado pelo usuário.")
    return renamed_files_count

def main():
    setup_logging()
    logging.info("="*54 + "\n  INICIANDO SCRIPT DE CORREÇÃO DE CAMINHOS (Pastas e Arquivos)\n" + "="*54)
    stats = get_directory_stats(TARGET_DIRECTORY)
    long_dirs, long_files = triage_paths(TARGET_DIRECTORY)
    if long_dirs is None: return
    if not long_dirs and not long_files:
        logging.info("Nenhum problema de caminho longo encontrado.")
    renamed_dirs, renamed_files = 0, 0
    if long_dirs:
        logging.warning(f"RELATÓRIO DE PROBLEMAS: {len(long_dirs)} diretórios com caminho muito longo encontrados.")
        try:
            proceed = input("Deseja iniciar a FASE 1 para corrigir os DIRETÓRIOS? (s/n): ").lower()
        except KeyboardInterrupt:
            logging.warning("\nOperação interrompida."); proceed = 'n'
        if proceed == 's':
            renamed_dirs = process_long_dirs(long_dirs, long_files)
        else: logging.info("Fase 1 (Diretórios) pulada pelo usuário.")
    long_files = [f for f in long_files if len(f) > PATH_LIMIT]
    if long_files:
        logging.warning(f"RELATÓRIO DE PROBLEMAS: {len(long_files)} arquivos com caminho longo restantes para corrigir.")
        try:
            proceed = input("Deseja iniciar a FASE 2 para corrigir os ARQUIVOS? (s/n): ").lower()
        except KeyboardInterrupt:
            logging.warning("\nOperação interrompida."); proceed = 'n'
        if proceed == 's':
            renamed_files = process_long_files(long_files)
        else: logging.info("Fase 2 (Arquivos) pulada pelo usuário.")
    logging.info("="*54 + "\n                  PROCESSO CONCLUÍDO                  \n" + "="*54)
    logging.info("Resumo das Ações:")
    logging.info(f" - Diretórios com caminho longo corrigidos: {renamed_dirs}")
    logging.info(f" - Arquivos com caminho longo corrigidos..: {renamed_files}")
    logging.info("------------------------------------------------------")
    logging.info("Estatísticas Finais do Diretório Alvo:")
    logging.info(f" - Total de Pastas..........: {stats[1]}")
    logging.info(f" - Total de Arquivos........: {stats[0]}")
    logging.info(f" - Tamanho Total em Disco...: {stats[2]}")
    logging.info("="*54)

if __name__ == "__main__":
    main()
