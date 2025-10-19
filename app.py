




# -*- coding: utf-8 -*-

import os
import subprocess
import re
import requests
from flask import Flask, render_template, request, jsonify, send_file
from elevenlabs.client import ElevenLabs
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'outputs'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Characters configuration
CHARACTERS = {
    "Izzettin": "ViSNE020Z1wEV4uZomv5",
    "Dumrul": "UBXZKOKbt62aLQHhc1Jm",
    "Capitain": "LqRJyheTSYXXkFJm0kOH",
    "Cuxi Ourcay": "uDhfdG2VwEjWZ4JYzggn"
}

# Simple Built-in ElevenLabs Tags (FIXED - Works perfectly!)
MOOD_DIRECTIONS = {
    # Core Emotions
    "neutral": {"tag": "", "label": "Neutral", "icon": "😐"},
    "happy": {"tag": "[happy]", "label": "Happy", "icon": "😊"},
    "sad": {"tag": "[sad]", "label": "Sad", "icon": "😢"},
    "angry": {"tag": "[angry]", "label": "Angry", "icon": "😠"},
    "fearful": {"tag": "[fearful]", "label": "Fearful", "icon": "😨"},
    
    # High Intensity
    "excited": {"tag": "[excited]", "label": "Excited", "icon": "😃"},
    "crying": {"tag": "[crying]", "label": "Crying", "icon": "😭"},
    "furious": {"tag": "[furious]", "label": "Furious", "icon": "😡"},
    "terrified": {"tag": "[terrified]", "label": "Terrified", "icon": "😱"},
    
    # Actions & Delivery
    "laughs": {"tag": "[laughs]", "label": "Laughs", "icon": "😂"},
    "shouting": {"tag": "[shouting]", "label": "Shouting", "icon": "📢"},
    "whispering": {"tag": "[whispering]", "label": "Whisper", "icon": "🤫"},
    
    # Character & Social
    "sarcastic": {"tag": "[sarcastic]", "label": "Sarcastic", "icon": "🙄"},
    "curious": {"tag": "[curious]", "label": "Curious", "icon": "🤔"},
    "playful": {"tag": "[playful]", "label": "Playful", "icon": "😸"},
    "mysterious": {"tag": "[mysterious]", "label": "Mysterious", "icon": "🕵️"},
    
    # States & Moods
    "surprised": {"tag": "[surprised]", "label": "Surprised", "icon": "😲"},
    "confused": {"tag": "[confused]", "label": "Confused", "icon": "😕"},
    "tired": {"tag": "[tired]", "label": "Tired", "icon": "😴"},
    "bored": {"tag": "[bored]", "label": "Bored", "icon": "😑"},
    
    # Custom - for theatrical directions
    "custom": {
        "tag": "",
        "label": "✍️ Custom",
        "icon": "🎭",
        "description": "Write your own theatrical direction"
    }
}

# Background sounds
SOUND_EFFECTS = {
    "none": "No background",
    "kitchen": "Kitchen ambience with pots and pans clanging, dishes being washed, water running, gentle cooking sounds",
    "storm": "Ocean storm with crashing waves, howling wind, and distant thunder",
    "forest": "Forest ambience with birds chirping, leaves rustling, gentle breeze",
    "city": "City street ambience with traffic, people talking, distant sirens",
    "cafe": "Busy café with coffee machine, cups clinking, gentle chatter",
}

def initialize_client():
    """Initialize ElevenLabs client"""
    api_key = os.getenv("API_KEY")
    if not api_key:
        raise Exception("API_KEY not found in .env file")
    return ElevenLabs(api_key=api_key)

def check_ollama_running():
    """Check if Ollama is running locally"""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            data = response.json()
            # Check if llama model is available
            models = data.get('models', [])
            has_llama = any('llama' in model.get('name', '').lower() for model in models)
            return has_llama
        return False
    except Exception as e:
        print(f"Ollama check failed: {e}")
        return False

def improve_direction_straight_ollama(direction_text):
    """
    Mode 1: STRAIGHT CORRECTION using Ollama
    Only fixes grammar, spelling, and clarity without changing meaning
    """
    if not direction_text.strip():
        return direction_text
    
    prompt = f"""Fix ONLY grammar and spelling. Return ONLY the corrected text with NO explanation.

Input: {direction_text}
Output:"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.1:8b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.0,
                    "num_predict": 50,
                    "top_p": 0.1,
                    "stop": ["\n", "Input:", "Example:", "?", "Is that"],
                }
            },
            timeout=15
        )
        
        if response.status_code == 200:
            result = response.json()
            corrected = result.get('response', '').strip()
            
            # Aggressive cleaning
            corrected = corrected.replace('[', '').replace(']', '')
            corrected = corrected.replace('"', '').replace("'", '')
            corrected = corrected.strip()
            
            # Remove common prefixes
            prefixes_to_remove = [
                'output:', 'fixed:', 'corrected:', 'here:', 'answer:',
                'result:', 'i think', 'is that', 'you had', 'correct'
            ]
            for prefix in prefixes_to_remove:
                if corrected.lower().startswith(prefix):
                    corrected = corrected[len(prefix):].strip()
                    corrected = corrected.lstrip(':').strip()
            
            # Take only first line
            corrected = corrected.split('\n')[0].strip()
            
            # If still too long or contains question mark, use original
            if len(corrected) > 80 or '?' in corrected:
                return direction_text
            
            return corrected if corrected else direction_text
        
        return direction_text
        
    except Exception as e:
        print(f"Ollama straight correction failed: {e}")
        return direction_text

def improve_direction_contextual_ollama(direction_text, story_context):
    """
    Mode 2: CONTEXTUAL CORRECTION using Ollama
    Improves the direction based on story context, making it dramatic
    """
    if not direction_text.strip():
        return direction_text
    
    context_hint = f" Context: {story_context[:100]}" if story_context else ""
    
    prompt = f"""Transform into a theatrical direction for voice acting. Return ONLY the direction with NO explanation.

Input: {direction_text}{context_hint}
Theatrical direction:"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.1:8b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "num_predict": 60,
                    "top_p": 0.2,
                    "stop": ["\n\n", "Input:", "Example:", "?", "Is that", "This means"],
                }
            },
            timeout=15
        )
        
        if response.status_code == 200:
            result = response.json()
            improved = result.get('response', '').strip()
            
            # Aggressive cleaning
            improved = improved.replace('[', '').replace(']', '')
            improved = improved.replace('"', '').replace("'", '')
            improved = improved.strip()
            
            # Remove common prefixes
            prefixes_to_remove = [
                'theatrical direction:', 'direction:', 'output:', 'here:', 
                'answer:', 'result:', 'i think', 'is that', 'you had', 
                'this means', 'correct'
            ]
            for prefix in prefixes_to_remove:
                if improved.lower().startswith(prefix):
                    improved = improved[len(prefix):].strip()
                    improved = improved.lstrip(':').strip()
            
            # Take only first line
            improved = improved.split('\n')[0].strip()
            
            # If too long or contains question mark, use original
            if len(improved) > 100 or '?' in improved:
                return direction_text
            
            return improved if improved else direction_text
        
        return direction_text
        
    except Exception as e:
        print(f"Ollama contextual improvement failed: {e}")
        return direction_text

def split_into_sentences(text):
    """Split text into sentences based on . ! ? :"""
    sentences = re.split(r'([.!?:]+)', text)
    result = []
    for i in range(0, len(sentences) - 1, 2):
        sentence = sentences[i].strip()
        punctuation = sentences[i + 1] if i + 1 < len(sentences) else ""
        if sentence:
            result.append(sentence + punctuation)
    return result

def build_text_with_moods(sentences, moods, custom_directions=None):
    """Build final text with mood directions"""
    final_text = ""
    
    for i, sentence in enumerate(sentences):
        mood_key = moods.get(str(i), "neutral")
        
        # Check if it's a custom direction
        if mood_key == "custom" and custom_directions and str(i) in custom_directions:
            custom_dir = custom_directions[str(i)].strip()
            if custom_dir:
                mood_tag = f"[{custom_dir}]"
            else:
                mood_tag = ""
        else:
            mood_tag = MOOD_DIRECTIONS.get(mood_key, MOOD_DIRECTIONS["neutral"])["tag"]
        
        if mood_tag:
            final_text += mood_tag + " " + sentence + " "
        else:
            final_text += sentence + " "
    
    return final_text.strip()

def generate_dialogue(client, text, voice_id):
    """Generate dialogue audio"""
    print("=" * 60)
    print("🎤 TEXT BEING SENT TO ELEVENLABS:")
    print(text)
    print("=" * 60)
    
    try:
        audio = client.text_to_speech.convert(
            voice_id=voice_id,
            text=text,
            model_id="eleven_v3",
            output_format="mp3_44100_192",
            voice_settings={
                "stability": 0.0,
                "similarity_boost": 0.75
            }
        )
        
        filename = os.path.join(app.config['UPLOAD_FOLDER'], "temp_dialogue.mp3")
        with open(filename, "wb") as f:
            for chunk in audio:
                f.write(chunk)
        
        print("✅ Dialogue generated successfully")
        return filename
        
    except Exception as e:
        print(f"❌ ElevenLabs API Error: {e}")
        raise Exception(f"Failed to generate dialogue: {str(e)}")

def generate_sound_effect(client, prompt):
    """Generate background sound effect"""
    result = client.text_to_sound_effects.convert(
        text=prompt,
        duration_seconds=30,
        prompt_influence=0.5
    )
    
    filename = os.path.join(app.config['UPLOAD_FOLDER'], "temp_sfx.mp3")
    with open(filename, "wb") as f:
        for chunk in result:
            f.write(chunk)
    
    return filename

def mix_audio_ffmpeg(dialogue_file, sfx_file, output_file, sfx_volume_db):
    """Mix dialogue with background using FFmpeg"""
    cmd = [
        "ffmpeg",
        "-i", dialogue_file,
        "-i", sfx_file,
        "-filter_complex",
        f"[1:a]volume={sfx_volume_db}dB,aloop=loop=-1:size=2e+09[bg];"
        f"[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2",
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        "-y",
        output_file
    ]
    
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    if result.returncode == 0:
        if os.path.exists(dialogue_file):
            os.remove(dialogue_file)
        if os.path.exists(sfx_file):
            os.remove(sfx_file)
        return True
    return False

@app.route('/')
def index():
    """Render main page"""
    return render_template('index.html', 
                         characters=CHARACTERS,
                         moods=MOOD_DIRECTIONS,
                         sound_effects=SOUND_EFFECTS)

@app.route('/api/analyze-text', methods=['POST'])
def analyze_text():
    """Analyze text and return sentences"""
    data = request.json
    text = data.get('text', '')
    
    sentences = split_into_sentences(text)
    
    return jsonify({
        'success': True,
        'sentences': sentences
    })

@app.route('/api/check-ollama', methods=['GET'])
def check_ollama():
    """Check if Ollama is running and has a model"""
    is_running = check_ollama_running()
    return jsonify({
        'running': is_running,
        'message': 'Ollama is ready!' if is_running else 'Ollama not detected. Please start Ollama and pull llama3.1:8b'
    })

@app.route('/api/improve-direction', methods=['POST'])
def improve_direction():
    """Improve theatrical direction with Ollama (local Llama)"""
    try:
        data = request.json
        direction = data.get('direction', '').strip()
        mode = data.get('mode', 'straight')
        story_context = data.get('storyContext', '')
        
        if not direction:
            return jsonify({'success': False, 'error': 'No direction provided'})
        
        if not check_ollama_running():
            return jsonify({
                'success': False, 
                'error': 'Ollama is not running or no Llama model found',
                'original': direction,
                'help': 'Please start Ollama with: ollama serve\nThen pull model: ollama pull llama3.1:8b'
            })
        
        if mode == 'contextual':
            improved = improve_direction_contextual_ollama(direction, story_context)
        else:
            improved = improve_direction_straight_ollama(direction)
        
        return jsonify({
            'success': True,
            'original': direction,
            'improved': improved,
            'mode': mode
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate', methods=['POST'])
def generate():
    """Generate audio with mood directions"""
    try:
        data = request.json
        
        character_name = data.get('character')
        text = data.get('text')
        moods = data.get('moods', {})
        custom_directions = data.get('customDirections', {})
        background = data.get('background')
        custom_background = data.get('customBackground', '')
        volume = data.get('volume', -20)
        auto_improve = data.get('autoImprove', False)
        story_context = data.get('storyContext', '')
        
        if not character_name or character_name not in CHARACTERS:
            return jsonify({'success': False, 'error': 'Invalid character'}), 400
        
        if not text:
            return jsonify({'success': False, 'error': 'No text provided'}), 400
        
        voice_id = CHARACTERS[character_name]
        
        client = initialize_client()
        ollama_available = check_ollama_running() if auto_improve else False
        
        if ollama_available and custom_directions and auto_improve:
            print("🤖 Auto-improving custom directions with Ollama...")
            for idx, direction in custom_directions.items():
                if direction.strip():
                    improved = improve_direction_contextual_ollama(direction, story_context)
                    custom_directions[idx] = improved
                    print(f"   Sentence {idx}: '{direction}' → '{improved}'")
        
        sentences = split_into_sentences(text)
        text_with_moods = build_text_with_moods(sentences, moods, custom_directions)
        
        dialogue_file = generate_dialogue(client, text_with_moods, voice_id)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if background == "none":
            output_filename = f"{character_name}_{timestamp}.mp3"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            os.rename(dialogue_file, output_path)
            
            return jsonify({
                'success': True,
                'filename': output_filename,
                'message': 'Dialogue generated successfully!'
            })
        
        if background == "custom" and custom_background:
            sfx_prompt = custom_background
            sfx_name = "custom"
        else:
            sfx_prompt = SOUND_EFFECTS.get(background, SOUND_EFFECTS["kitchen"])
            sfx_name = background
        
        sfx_file = generate_sound_effect(client, sfx_prompt)
        
        output_filename = f"{character_name}_{sfx_name}_{timestamp}.mp3"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
        
        success = mix_audio_ffmpeg(dialogue_file, sfx_file, output_path, volume)
        
        if success:
            return jsonify({
                'success': True,
                'filename': output_filename,
                'message': 'Audio generated and mixed successfully!'
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to mix audio'}), 500
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/download/<filename>')
def download(filename):
    """Download generated audio file"""
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    return jsonify({'error': 'File not found'}), 404

@app.route('/api/play/<filename>')
def play(filename):
    """Stream audio file for playback"""
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(file_path):
        return send_file(file_path, mimetype='audio/mpeg')
    return jsonify({'error': 'File not found'}), 404

if __name__ == '__main__':
    # Startup checks
    print("\n" + "=" * 60)
    print("🎬 CARTOON VOICE GENERATOR - STARTING UP")
    print("=" * 60)
    
    # Check ElevenLabs API
    try:
        api_key = os.getenv("API_KEY")
        if api_key:
            print("✅ ElevenLabs API Key found")
        else:
            print("❌ WARNING: ElevenLabs API Key missing in .env file")
    except:
        print("❌ ERROR: Cannot load .env file")
    
    # Check Ollama
    if check_ollama_running():
        print("✅ Ollama is running with Llama model ready")
        print("   AI text improvements: ENABLED")
    else:
        print("⚠️  Ollama not detected (optional)")
        print("   AI text improvements: DISABLED")
        print("   To enable: Run 'ollama serve' then 'ollama pull llama3.1:8b'")
    
    print("=" * 60)
    print("🌐 Server starting at: http://localhost:5000")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=5000)