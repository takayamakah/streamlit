import streamlit as st
from gtts import gTTS
import whisper
import io
import tempfile
import os

# --- Configuração da Página e Cache ---

# Configura o título da página e o layout
st.set_page_config(page_title="Conversor Áudio/Texto", layout="centered")

# Carregar o modelo do Whisper é pesado.
# Usamos @st.cache_resource para que ele seja carregado apenas uma vez.
@st.cache_resource
def load_whisper_model():
    print("Carregando modelo Whisper...")
    model = whisper.load_model("small")
    print("Modelo Whisper carregado.")
    return model

# Carrega o modelo no início
model = load_whisper_model()


# --- Funções de Conversão (Adaptadas) ---

def convert_text_to_audio(text_content):
    """
    Recebe uma string de texto e retorna os bytes de um arquivo MP3.
    """
    # Cria um objeto 'file-like' em memória para salvar o áudio
    audio_fp = io.BytesIO() 
    
    tts = gTTS(text=text_content, lang='pt')
    
    # Salva o áudio no objeto em memória em vez de um arquivo físico
    tts.save(audio_fp)
    
    # Reposiciona o "cursor" para o início do arquivo em memória
    audio_fp.seek(0)
    
    # Retorna os bytes puros do áudio
    return audio_fp.getvalue()

def convert_audio_to_text(uploaded_audio_file):
    """
    Recebe um arquivo de áudio (do st.file_uploader) e retorna o texto transrito.
    """
    
    # O Whisper precisa de um caminho de arquivo no disco.
    # Criamos um arquivo temporário para salvar o áudio enviado.
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
        # Escreve o conteúdo do arquivo enviado no arquivo temporário
        tmp_file.write(uploaded_audio_file.getvalue())
        tmp_file_path = tmp_file.name

    # Agora, podemos usar o caminho do arquivo temporário com o Whisper
    try:
        result = model.transcribe(tmp_file_path, language="pt")
        transcribed_text = result["text"]
    except Exception as e:
        st.error(f"Erro na transcrição: {e}")
        transcribed_text = ""
    finally:
        # Garante que o arquivo temporário seja excluído
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)
            
    return transcribed_text


# --- Interface do Streamlit (UI) ---

st.title("🔄 Conversor de Mídia")
st.markdown("Envie um arquivo `.txt` para converter em áudio ou um arquivo de áudio (`.mp3`, `.wav`, `.m4a`) para transcrever.")

# 1. Componente de Upload
uploaded_file = st.file_uploader("Escolha seu arquivo:",
                                 type=["txt", "mp3", "wav", "m4a", "ogg"])

if uploaded_file is not None:
    
    # Verifica o TIPO de arquivo enviado
    file_type = uploaded_file.type

    # --- ROTA 1: ARQUIVO DE TEXTO (.txt) ---
    if file_type == "text/plain":
        st.subheader("Conversão: Texto para Áudio 🔊")
        
        # Lê o conteúdo do arquivo de texto
        # Precisamos decodificar os bytes lidos para uma string utf-8
        string_data = uploaded_file.getvalue().decode("utf-8")
        
        st.text_area("Texto original:", string_data, height=200, disabled=True)
        
        # Botão para iniciar a conversão
        if st.button("Gerar Áudio MP3"):
            with st.spinner("Convertendo texto para áudio... Por favor, aguarde."):
                # Chama a função de conversão
                audio_bytes = convert_text_to_audio(string_data)
                
                st.success("Áudio gerado com sucesso!")
                
                # Exibe o player de áudio
                st.audio(audio_bytes, format="audio/mp3")
                
                # 2. Botão de Download para o áudio
                st.download_button(
                    label="Baixar arquivo .mp3",
                    data=audio_bytes,
                    file_name=f"{uploaded_file.name.split('.')[0]}_convertido.mp3",
                    mime="audio/mp3"
                )

    # --- ROTA 2: ARQUIVO DE ÁUDIO (.mp3, .wav, etc.) ---
    elif file_type.startswith("audio/"):
        st.subheader("Conversão: Áudio para Texto 📝")
        
        # Exibe o player de áudio do arquivo enviado
        st.audio(uploaded_file.getvalue(), format=uploaded_file.type)
        
        # Botão para iniciar a conversão
        if st.button("Transcrever Áudio"):
            with st.spinner("Transcrevendo áudio com Whisper... Isso pode levar um momento."):
                # Chama a função de transcrição
                # Passamos o objeto de arquivo 'uploaded_file' diretamente
                transcribed_text = convert_audio_to_text(uploaded_file)
                
                st.success("Transcrição concluída!")
                
                st.text_area("Texto transcrito:", transcribed_text, height=200)
                
                # 2. Botão de Download para o texto
                st.download_button(
                    label="Baixar arquivo .txt",
                    data=transcribed_text.encode("utf-8"), # Codifica a string para bytes
                    file_name=f"{uploaded_file.name.split('.')[0]}_transcrito.txt",
                    mime="text/plain"
                )