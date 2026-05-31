import os
import pygame
import random

# Get the directory of this file and build path relative to it
GAME_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(os.path.dirname(os.path.dirname(GAME_DIR)), "assets", "sounds")

class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.bat_sounds = []
        self.spider_sounds = []
        self.load_sounds()
    
    def load_sounds(self):
        """Load all sound files from the sounds directory"""
        if not os.path.exists(SOUND_DIR):
            print(f"Warning: Sound directory {SOUND_DIR} not found")
            return
        
        sound_files = [
            "arrow whoosh.wav",
            "coin collect.wav",
            "correct answer.wav",
            "death.wav",
            "deltarune.wav",
            "explosion.wav",
            "footstep 1.wav",
            "footstep 2.wav",
            "footstep 3.wav",
            "hint.wav",
            "hurt.wav",
            "menu change.wav",
            "menu move cursor.wav",
            "menu select.wav",
            "portal woosh.wav",
            "spawn.wav",
            "wrong answer.wav"
        ]
        
        for sound_file in sound_files:
            path = os.path.join(SOUND_DIR, sound_file)
            try:
                sound = pygame.mixer.Sound(path)
                # Map filenames to logical sound names
                sound_name = sound_file.replace(".wav", "").lower()
                self.sounds[sound_name] = sound
            except Exception as e:
                print(f"Warning: Could not load sound {sound_file}: {e}")
        
        # Load bat sounds
        for i in range(1, 4):
            bat_file = f"bat sounds {i}.wav"
            path = os.path.join(SOUND_DIR, bat_file)
            try:
                sound = pygame.mixer.Sound(path)
                self.bat_sounds.append(sound)
            except Exception as e:
                print(f"Warning: Could not load sound {bat_file}: {e}")
        
        # Load spider sounds
        for i in range(1, 4):
            spider_file = f"spider sounds {i}.wav"
            path = os.path.join(SOUND_DIR, spider_file)
            try:
                sound = pygame.mixer.Sound(path)
                self.spider_sounds.append(sound)
            except Exception as e:
                print(f"Warning: Could not load sound {spider_file}: {e}")
    
    def play(self, sound_name):
        """Play a sound by name"""
        if sound_name in self.sounds:
            sound = self.sounds[sound_name]
            # Increase volume for arrow whoosh by playing twice simultaneously
            if sound_name == "arrow whoosh":
                sound.set_volume(1.0)  # Max volume
                sound.play()
                sound.play()  # Play again on a different channel for amplified effect
            else:
                sound.play()
        else:
            print(f"Warning: Sound '{sound_name}' not found")
    
    def play_footstep(self):
        """Play a random footstep sound"""
        footstep = random.choice(["footstep 1", "footstep 2", "footstep 3"])
        self.play(footstep)
    
    def play_bat_sound(self):
        """Play a random bat sound"""
        if self.bat_sounds:
            random.choice(self.bat_sounds).play()
    
    def play_spider_sound(self):
        """Play a random spider sound"""
        if self.spider_sounds:
            random.choice(self.spider_sounds).play()
    def play_deltarune_bg(self):
        """Play the deltarune sound as background music with low volume"""
        if "deltarune" in self.sounds:
            sound = self.sounds["deltarune"]
            sound.set_volume(0.2)  # Set up to 20% volume for soft background
            sound.play(-1)  # -1 means loop indefinitely
    def stop_deltarune_bg(self):
        """Stop the deltarune background music"""
        if "deltarune" in self.sounds:
            sound = self.sounds["deltarune"]
            sound.stop()