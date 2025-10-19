




// -*- coding: utf-8 -*-

let currentFilename = null;
let analyzedSentences = [];

// Character selection
document.querySelectorAll('input[name="character"]').forEach(radio => {
    radio.addEventListener('change', () => {
        console.log('Selected character:', radio.value);
    });
});

// Background selection - show/hide custom input
document.querySelectorAll('input[name="background"]').forEach(radio => {
    radio.addEventListener('change', () => {
        const customSection = document.getElementById('customBgSection');
        if (radio.value === 'custom') {
            customSection.style.display = 'block';
        } else {
            customSection.style.display = 'none';
        }
    });
});

// Volume slider
const volumeSlider = document.getElementById('volumeSlider');
const volumeValue = document.getElementById('volumeValue');

volumeSlider.addEventListener('input', () => {
    volumeValue.textContent = volumeSlider.value;
});

// Analyze button
document.getElementById('analyzeBtn').addEventListener('click', async () => {
    const text = document.getElementById('dialogueText').value.trim();
    
    if (!text) {
        alert('Please enter some dialogue text first!');
        return;
    }
    
    try {
        const response = await fetch('/api/analyze-text', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text })
        });
        
        const data = await response.json();
        
        if (data.success) {
            analyzedSentences = data.sentences;
            displaySentences(data.sentences);
            
            // Show context section
            document.getElementById('contextSection').style.display = 'block';
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to analyze text');
    }
});

function displaySentences(sentences) {
    const moodSection = document.getElementById('moodSection');
    const sentencesList = document.getElementById('sentencesList');
    
    sentencesList.innerHTML = '';
    
    // Simple moods matching Python - FIXED EMOJIS
    const moods = {
        neutral: { icon: '😐', label: 'Neutral' },
        happy: { icon: '😊', label: 'Happy' },
        sad: { icon: '😢', label: 'Sad' },
        angry: { icon: '😠', label: 'Angry' },
        fearful: { icon: '😨', label: 'Fearful' },
        excited: { icon: '😃', label: 'Excited' },
        crying: { icon: '😭', label: 'Crying' },
        furious: { icon: '😡', label: 'Furious' },
        terrified: { icon: '😱', label: 'Terrified' },
        laughs: { icon: '😂', label: 'Laughs' },
        shouting: { icon: '📢', label: 'Shouting' },
        whispering: { icon: '🤫', label: 'Whisper' },
        sarcastic: { icon: '🙄', label: 'Sarcastic' },
        curious: { icon: '🤔', label: 'Curious' },
        playful: { icon: '😸', label: 'Playful' },
        mysterious: { icon: '🕵️', label: 'Mysterious' },
        surprised: { icon: '😲', label: 'Surprised' },
        confused: { icon: '😕', label: 'Confused' },
        tired: { icon: '😴', label: 'Tired' },
        bored: { icon: '😑', label: 'Bored' },
        custom: { icon: '🎭', label: '✍️ Custom' }
    };
    
    sentences.forEach((sentence, index) => {
        const sentenceDiv = document.createElement('div');
        sentenceDiv.className = 'sentence-item';
        
        const sentenceText = document.createElement('div');
        sentenceText.className = 'sentence-text';
        sentenceText.textContent = `${index + 1}. ${sentence}`;
        
        const moodOptions = document.createElement('div');
        moodOptions.className = 'mood-options';
        
        // Create mood radio buttons
        Object.entries(moods).forEach(([key, mood]) => {
            const moodDiv = document.createElement('div');
            moodDiv.className = 'mood-radio';
            
            const input = document.createElement('input');
            input.type = 'radio';
            input.name = `mood_${index}`;
            input.value = key;
            input.id = `mood_${index}_${key}`;
            if (key === 'neutral') input.checked = true;
            
            // Show custom input when custom is selected
            input.addEventListener('change', () => {
                const customInput = document.getElementById(`customDirection_${index}`);
                if (customInput) {
                    customInput.style.display = key === 'custom' ? 'block' : 'none';
                }
            });
            
            const label = document.createElement('label');
            label.className = 'mood-label';
            label.htmlFor = `mood_${index}_${key}`;
            
            const icon = document.createElement('span');
            icon.className = 'mood-icon';
            icon.textContent = mood.icon;
            
            const name = document.createElement('span');
            name.className = 'mood-name';
            name.textContent = mood.label;
            
            label.appendChild(icon);
            label.appendChild(name);
            moodDiv.appendChild(input);
            moodDiv.appendChild(label);
            moodOptions.appendChild(moodDiv);
        });
        
        sentenceDiv.appendChild(sentenceText);
        sentenceDiv.appendChild(moodOptions);
        
        // Add custom direction input (hidden by default)
        const customDirectionDiv = document.createElement('div');
        customDirectionDiv.id = `customDirection_${index}`;
        customDirectionDiv.className = 'custom-direction-input';
        customDirectionDiv.style.display = 'none';
        
        customDirectionDiv.innerHTML = `
            <label>✍️ Write your theatrical direction:</label>
            <textarea 
                id="customDirectionText_${index}" 
                placeholder="e.g., urgent, shouting against the wind&#10;or: terrified, voice trembling, as if ship is sinking"
                rows="2"></textarea>
            <div class="improve-buttons">
                <button class="btn-improve btn-improve-straight" onclick="improveDirection(${index}, 'straight')">
                    🔧 Fix Grammar
                </button>
                <button class="btn-improve btn-improve-contextual" onclick="improveDirection(${index}, 'contextual')">
                    ✨ Make Dramatic
                </button>
            </div>
            <small class="hint">💡 Tip: Write in any language - AI will help improve it!</small>
        `;
        
        sentenceDiv.appendChild(customDirectionDiv);
        sentencesList.appendChild(sentenceDiv);
    });
    
    moodSection.style.display = 'block';
    moodSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// Improve direction function
async function improveDirection(sentenceIndex, mode) {
    const textarea = document.getElementById(`customDirectionText_${sentenceIndex}`);
    const originalText = textarea.value.trim();
    
    if (!originalText) {
        alert('Please write a direction first!');
        return;
    }
    
    // Get story context if provided
    const storyContext = document.getElementById('storyContext').value.trim();
    
    // Show loading
    textarea.disabled = true;
    const buttons = document.querySelectorAll(`#customDirection_${sentenceIndex} .btn-improve`);
    buttons.forEach(btn => {
        btn.disabled = true;
        btn.innerHTML = '⏳ Processing...';
    });
    
    try {
        const response = await fetch('/api/improve-direction', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ 
                direction: originalText,
                mode: mode,
                storyContext: storyContext
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            const improved = data.improved;
            const modeLabel = mode === 'straight' ? 'Grammar Fixed' : 'Made Dramatic';
            
            // Show comparison
            const message = `${modeLabel}:\n\n` +
                          `Original:\n"${originalText}"\n\n` +
                          `Improved:\n"${improved}"\n\n` +
                          `Use improved version?`;
            
            if (confirm(message)) {
                textarea.value = improved;
                textarea.style.border = '2px solid #10b981';
                setTimeout(() => {
                    textarea.style.border = '';
                }, 2000);
            }
        } else {
            alert(data.error || 'Could not improve direction. Using original.');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Error improving direction. Check console for details.');
    } finally {
        textarea.disabled = false;
        buttons.forEach((btn, idx) => {
            btn.disabled = false;
            if (idx === 0) {
                btn.innerHTML = '🔧 Fix Grammar';
            } else {
                btn.innerHTML = '✨ Make Dramatic';
            }
        });
    }
}

// Generate button
document.getElementById('generateBtn').addEventListener('click', async () => {
    const character = document.querySelector('input[name="character"]:checked').value;
    const text = document.getElementById('dialogueText').value.trim();
    const background = document.querySelector('input[name="background"]:checked').value;
    const customBackground = document.getElementById('customBackground').value.trim();
    const volume = parseInt(volumeSlider.value);
    const autoImprove = document.getElementById('autoImproveToggle').checked;
    const storyContext = document.getElementById('storyContext').value.trim();
    
    if (!text) {
        alert('Please enter dialogue text!');
        return;
    }
    
    // Collect moods and custom directions
    const moods = {};
    const customDirections = {};
    
    analyzedSentences.forEach((_, index) => {
        const selected = document.querySelector(`input[name="mood_${index}"]:checked`);
        if (selected) {
            moods[index] = selected.value;
            
            // If custom mood is selected, get the custom direction
            if (selected.value === 'custom') {
                const customText = document.getElementById(`customDirectionText_${index}`);
                if (customText && customText.value.trim()) {
                    customDirections[index] = customText.value.trim();
                }
            }
        }
    });
    
    // Show progress
    const generateBtn = document.getElementById('generateBtn');
    const btnText = generateBtn.querySelector('.btn-text');
    const btnLoading = generateBtn.querySelector('.btn-loading');
    const progressSection = document.getElementById('progressSection');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    
    generateBtn.disabled = true;
    btnText.style.display = 'none';
    btnLoading.style.display = 'inline-block';
    progressSection.style.display = 'block';
    
    // Simulate progress
    let progress = 0;
    const progressInterval = setInterval(() => {
        progress += Math.random() * 15;
        if (progress > 90) progress = 90;
        progressFill.style.width = progress + '%';
    }, 500);
    
    try {
        if (autoImprove) {
            progressText.textContent = '✨ Improving directions with AI...';
        } else {
            progressText.textContent = '🎙️ Generating dialogue...';
        }
        
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                character,
                text,
                moods,
                customDirections,
                background,
                customBackground,
                volume,
                autoImprove,
                storyContext
            })
        });
        
        const data = await response.json();
        
        clearInterval(progressInterval);
        progressFill.style.width = '100%';
        
        if (data.success) {
            currentFilename = data.filename;
            showResult(data.filename);
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        clearInterval(progressInterval);
        console.error('Error:', error);
        alert('Failed to generate audio. Please try again.');
    } finally {
        generateBtn.disabled = false;
        btnText.style.display = 'inline-block';
        btnLoading.style.display = 'none';
        setTimeout(() => {
            progressSection.style.display = 'none';
            progressFill.style.width = '0%';
        }, 1000);
    }
});

function showResult(filename) {
    const resultSection = document.getElementById('resultSection');
    const audioPlayer = document.getElementById('audioPlayer');
    
    audioPlayer.src = `/api/play/${filename}`;
    resultSection.style.display = 'block';
    resultSection.scrollIntoView({ behavior: 'smooth' });
}

// Download button
document.getElementById('downloadBtn').addEventListener('click', () => {
    if (currentFilename) {
        window.location.href = `/api/download/${currentFilename}`;
    }
});

// Generate another button
document.getElementById('generateAnotherBtn').addEventListener('click', () => {
    document.getElementById('resultSection').style.display = 'none';
    document.getElementById('dialogueText').value = '';
    document.getElementById('storyContext').value = '';
    document.getElementById('moodSection').style.display = 'none';
    document.getElementById('contextSection').style.display = 'none';
    window.scrollTo({ top: 0, behavior: 'smooth' });
});