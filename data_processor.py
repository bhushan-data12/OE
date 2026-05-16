import os
import io
import re
import speech_recognition as sr
from PyPDF2 import PdfReader
from pydub import AudioSegment

def clean_and_preprocess_text(text):
    """
    Cleans and preprocesses the text by removing extra whitespaces
    and normalizing newlines.
    """
    if not isinstance(text, str):
        return text
    text = re.sub(r' +', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()

def extract_text_from_pdf(file_path_or_bytes):
    try:
        reader = PdfReader(file_path_or_bytes)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return clean_and_preprocess_text(text)
    except Exception as e:
        return f"Error reading PDF: {e}"

def extract_text_from_txt(file_bytes):
    try:
        text = file_bytes.read().decode("utf-8")
        return clean_and_preprocess_text(text)
    except Exception as e:
        return f"Error reading TXT: {e}"

def convert_audio_to_text(audio_file_path):
    """
    Converts audio file to text using Google's Speech Recognition API.
    Handles long audio by splitting into chunks to prevent 'Bad Request' errors.
    """
    recognizer = sr.Recognizer()
    
    try:
        # Load audio using pydub
        audio = AudioSegment.from_file(audio_file_path)
    except Exception as e:
        return f"Error: Failed to read audio file. Details: {e}"
    
    # Split audio into 30 second chunks (30,000 milliseconds)
    chunk_length_ms = 30000 
    chunks = [audio[i:i+chunk_length_ms] for i in range(0, len(audio), chunk_length_ms)]
    
    full_text = ""
    
    for chunk in chunks:
        # Export chunk to an in-memory file-like object
        chunk_io = io.BytesIO()
        chunk.export(chunk_io, format="wav")
        chunk_io.seek(0)
        
        try:
            with sr.AudioFile(chunk_io) as source:
                audio_data = recognizer.record(source)
                try:
                    text = recognizer.recognize_google(audio_data)
                    full_text += text + " "
                except sr.UnknownValueError:
                    # Ignore silent or unintelligible chunks
                    pass
                except sr.RequestError as e:
                    # Return whatever we got so far + error
                    if full_text.strip():
                        return clean_and_preprocess_text(full_text) + f"\n[Warning: Service dropped out: {e}]"
                    return f"Error: Could not request results from speech recognition service; {e}"
        except Exception as e:
            pass
            
    if not full_text.strip():
        return "Error: Could not understand the audio."
        
    return clean_and_preprocess_text(full_text)
