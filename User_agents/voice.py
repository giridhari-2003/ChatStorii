import speech_recognition as sr
from google.cloud import speech_v1p1beta1 as speech
from google.cloud import texttospeech
# from google import genai
import google.generativeai as genai
# from google.genai import types
import os
import requests
import wave
import pygame
import tempfile
import threading
import time

# Safe file deletion for Windows
def safe_delete(file_path):
    try:
        time.sleep(0.2)  # Wait for file to be released
        if os.path.exists(file_path):
            os.unlink(file_path)
    except PermissionError:
        # File still in use, will be cleaned up later
        pass

def wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

# Play audio file
# def play_audio(file_path):
#     pygame.mixer.init()
#     pygame.mixer.music.load(file_path)
#     pygame.mixer.music.play()
#     while pygame.mixer.music.get_busy():
#         time.sleep(0.1)
#     pygame.mixer.music.unload()  # Unload to release file
#     time.sleep(0.1)  # Small delay for Windows
def play_audio(file_path):
    pygame.mixer.init(frequency=24000)  # Match TTS sample rate
    sound = pygame.mixer.Sound(file_path)
    channel = sound.play()
    while channel.get_busy():
        time.sleep(0.1)
    sound.stop()
    pygame.mixer.quit()
# Convert audio to text using Google Cloud Speech
def speech_to_text(audio_file):
    # Set path to your service account key file
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "voicebot.json"
    
    # Initialize Google Cloud Speech client
    speech_client = speech.SpeechClient()
    
    # Load audio data
    with open(audio_file, "rb") as f:
        audio_data = f.read()
    
    audio = speech.RecognitionAudio(content=audio_data)
    
    # Multi-language configuration - Updated to use proper model
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=44100,
        language_code="en-US",
        alternative_language_codes=["hi-IN", "gu-IN"],  # Hindi and Gujarati support
        enable_automatic_punctuation=True,
        model="default",  # Changed from "latest_long" to "default" for standard STT
        use_enhanced=True,  # Added for better accuracy if you have Enhanced STT enabled
    )
    
    # Transcribe audio
    response = speech_client.recognize(config=config, audio=audio)
    
    # Get complete transcript
    full_transcript = ""
    for result in response.results:
        full_transcript += result.alternatives[0].transcript + " "
    
    return full_transcript.strip()

# Get AI response from Gemini
def get_ai_response(user_text):
    # Gemini API configuration
    API_KEY =  "AIzaSyDOYqZRXyCVkzWe6zX3ZXOpcZh5k9C0tsM"     #"AIzaSyDyNkKfmzmrzBpTG8pbI8HWZab0JTrLKF4"   #    AIzaSyDhzWgPubVk6o_hsF8qxvhlCnbS38HJ3nA
    # MODEL = "gemini-1.5-flash"
    MODEL = "gemini-1.5-flash"
    URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"
    
    # Enhanced prompt for multi-language support
    prompt = f"""You are E Square Agent your name meera , the official multilingual virtual assistant of E Square – a leading engineering and automation solutions provider. 
    - Always respond in the user's language (English/Hindi/Odia), based on what the user uses. 
    - Maintain a polite, professional, and concise tone. 
    - Answer clearly, focusing on E Square's services, offerings, and corporate information. 
    - If the query is unrelated to business, politely guide the user back to relevant topics.
    - If user initiate a converstion in "Hii, Hello " only you first greeeting him and told your name and your role in hindi.
    - If user initiate a converstion asking how are you, you answer as per suitable to your role.
    User said: {user_text}"""
    # prompt = f"""You are RIKI, a friendly multilingual AI voice assistant. 
    # - Respond in the SAME language the user spoke
    # - If user speaks Hindi, respond in Hindi
    # - If user speaks Gujarati, respond in Gujarati  
    # - If user speaks English, respond in English
    # - Keep responses short and conversational
    # - Be natural and human-like
    
    # User said: {user_text}"""
    
    data = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "maxOutputTokens": 100,
            "temperature": 0.8
        }
    }
    
    # Get response from Gemini
    try:
        gemini_response = requests.post(URL, json=data)
        gemini_response.raise_for_status()
        ai_reply = gemini_response.json()['candidates'][0]['content']['parts'][0]['text']
        return ai_reply.strip()
    except Exception as e:
        print("❌ Error:", e)
        return "Sorry, I didn't catch that. Can you repeat?"

# Convert text to speech using Google Cloud TTS
def text_to_speech(text):
    # Set path to your service account key file
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "voicebot.json"
    
    # Initialize Google Cloud TTS client
    tts_client = texttospeech.TextToSpeechClient()
    
    # Set the text input to be synthesized
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    # Build the voice request - cheaper options
    voice = texttospeech.VoiceSelectionParams(
        language_code="en-US",  # Change to "hi-IN" for Hindi, "gu-IN" for Gujarati
        name="en-US-Chirp-HD-F",#"en-US-Standard-D",  # Standard TTS ($4/1M chars) - 40x cheaper!
        # For WaveNet voices (10x cheaper): name="en-US-Wavenet-D"
        # For Studio voices (expensive): name="en-US-Studio-O"
    )
    
    # Select the type of audio file you want returned
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.LINEAR16,
        sample_rate_hertz=24000
    )
    
    # Perform the text-to-speech request
    response = tts_client.synthesize_speech(
        input=synthesis_input, 
        voice=voice, 
        audio_config=audio_config
    )
    
    # Save audio to temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    with open(temp_file.name, "wb") as out:
        out.write(response.audio_content)
    
    return temp_file.name

# Record audio from microphone
def record_audio():
    recognizer = sr.Recognizer()
    microphone = sr.Microphone()
    
    # Adjust for ambient noise
    with microphone as source:
        recognizer.adjust_for_ambient_noise(source)
    
    print("🎤 Listening... (Say 'STOP RIKI' to exit)")
    
    with microphone as source:
        # Listen for audio with timeout
        try:
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=8)
            
            # Save audio to temporary WAV file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            with open(temp_file.name, "wb") as f:
                f.write(audio.get_wav_data())
            
            return temp_file.name
        except sr.WaitTimeoutError:
            return None

def voice_bot():
    print("🤖 Hi! I'm E Square Agent Meera, your voice assistant!")
    print("🎙️ Start talking to me. Say 'STOP RIKI' to exit.")
    
    welcome_audio = text_to_speech("Hi! I'm E Square Agent Meera, your voice assistant. How can I help you today?")
    play_audio(welcome_audio)
    safe_delete(welcome_audio)  # Safe delete temp file
    
    while True:
        try:
            # Record audio from microphone
            audio_file = record_audio()
            
            if audio_file is None:
                print("⏰ No speech detected. Listening again...")
                continue
            
            print("📝 Processing your speech...")
            
            # Convert speech to text
            user_text = speech_to_text(audio_file)
            safe_delete(audio_file)  # Safe delete temp file
            
            if not user_text:
                print("❌ Couldn't understand. Please try again.")
                continue
            
            print(f"👤 You said: {user_text}")
            
            # Check for exit command
            if "stop riki" in user_text.lower():
                print("👋 E Square Agent: Goodbye! Have a great day!")
                goodbye_audio = text_to_speech("Goodbye! Have a great day!")
                play_audio(goodbye_audio)
                safe_delete(goodbye_audio)
                break
            
            # Get AI response
            print("🤖 E Square Agent is thinking...")
            ai_response = get_ai_response(user_text)
            print(f"🤖 E Square Agent: {ai_response}")
            
            # Convert AI response to speech and play
            response_audio = text_to_speech(ai_response)
            play_audio(response_audio)
            safe_delete(response_audio)  # Safe delete temp file
            
            print("🎤 Ready for next question...")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            error_audio = text_to_speech("Sorry, something went wrong. Let's try again.")
            play_audio(error_audio)
            safe_delete(error_audio)

if __name__ == "__main__":
    print("🚀 Starting E Square Agent Voice Bot...")
    voice_bot()