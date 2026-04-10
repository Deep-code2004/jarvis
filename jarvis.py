import sys
import time
import os
import platform
import datetime
import webbrowser
import subprocess
import ctypes
from drive_integration import GoogleDriveManager

try:
    import speech_recognition as sr
    import pyttsx3
    import wikipedia
    import pyjokes
    import psutil
    from PIL import ImageGrab
    import pyautogui
    import google.generativeai as genai
except ImportError:
    print("Critical Failure: Missing required external dependencies.")
    print("Please install them using: pip install -r requirements.txt")
    sys.exit(1)

# Ensure terminal colors work on Windows
if os.name == 'nt':
    os.system('')

class JarvisAssist:
    def __init__(self):
        # Color Definitions
        self.BLUE = '\033[94m'
        self.CYAN = '\033[96m'
        self.GREEN = '\033[92m'
        self.YELLOW = '\033[93m'
        self.RED = '\033[91m'
        self.RESET = '\033[0m'
        self.BOLD = '\033[1m'
        
        # Initialize Text-to-Speech Engine
        print(f"{self.CYAN}Initializing TTS Engine...{self.RESET}")
        self.engine = pyttsx3.init('sapi5' if os.name == 'nt' else 'nsss')
        voices = self.engine.getProperty('voices')
        if voices:
            self.engine.setProperty('voice', voices[0].id) 
        self.engine.setProperty('rate', 170)
        
        # Initialize Speech Recognizer
        print(f"{self.CYAN}Initializing Speech Recognizer...{self.RESET}")
        self.recognizer = sr.Recognizer()
        
        # AI Vision Setup
        self.GEMINI_API_KEY = "AIzaSyAUQXn03CrBohDm95fnpVG9_RupCwwNPo0"
        if self.GEMINI_API_KEY:
            genai.configure(api_key=self.GEMINI_API_KEY)
            self.vision_model = genai.GenerativeModel('gemini-1.0-pro-vision-latest')
        else:
            self.vision_model = None
            
        # State Tracking
        self.is_active = False  # False = Background Standby, True = Active Conversation
        
        # Drive Integration
        self.drive = GoogleDriveManager()

    def speak(self, text):
        """Outputs audio and prints to console."""
        print(f"\n{self.CYAN}[J.A.R.V.I.S.]{self.RESET} {text}")
        self.engine.say(text)
        self.engine.runAndWait()

    def print_art(self):
        art = f"""{self.CYAN}{self.BOLD}
      _     _      ____  __     __  ___  ____  
     | |   / \\    |  _ \\ \\ \\   / / |_ _|/ ___| 
  _  | |  / _ \\   | |_) | \\ \\ / /   | | \\___ \\ 
 | |_| | / ___ \\  |  _ <   \\ V /    | |  ___) |
  \\___/ /_/   \\_\\ |_| \\_\\   \\_/    |___||____/ 
                                               
{self.BLUE}====================================================
           {self.GREEN}VOICE SYSTEMS ONLINE{self.BLUE}
===================================================={self.RESET}
"""
        os.system('cls' if os.name == 'nt' else 'clear')
        for line in art.splitlines():
            print(line)
            time.sleep(0.01)
        print()

    def greet(self):
        """Initial greeting based on time of day."""
        hour = datetime.datetime.now().hour
        if 0 <= hour < 12:
            greeting = "Good Morning, sir."
        elif 12 <= hour < 18:
            greeting = "Good Afternoon, sir."
        else:
            greeting = "Good Evening, sir."
        
        self.speak(f"{greeting} All core systems are functioning within normal parameters. I am actively listening.")

    def take_voice_command(self, in_standby=False):
        """Listens to the microphone and returns recognized text."""
        try:
            with sr.Microphone() as source:
                if in_standby:
                    print(f"\r{self.YELLOW}[STANDBY] Waiting for 'activate jarvis system'...{self.RESET}   ", end="", flush=True)
                else:
                    print(f"\r{self.GREEN}[ACTIVE] Listening for your command...{self.RESET}             ", end="", flush=True)
                
                self.recognizer.pause_threshold = 1
                self.recognizer.energy_threshold = 300
                self.recognizer.dynamic_energy_threshold = True
                # Dynamically recalibrate to avoid stale ambient noise profiles
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                
                try:
                    audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=8)
                    if not in_standby:
                        print(f"\r{self.CYAN}Processing...{self.RESET}                                   ", end="", flush=True)
                    query = self.recognizer.recognize_google(audio, language='en-US')
                    
                    if not in_standby:
                        print(f"\n{self.BLUE}[User]{self.RESET} {query}")
                    return query.lower()
                    
                except sr.WaitTimeoutError:
                    return "none"
                except sr.UnknownValueError:
                    if not in_standby:
                        print(f"\r{self.YELLOW}Voice not recognized, waiting...{self.RESET}                    ", end="", flush=True)
                    return "none"
                except sr.RequestError:
                    if not in_standby:
                        self.speak("Network error. Could not reach Speech Recognition service.")
                    return "none"
                    
        except OSError:
            print(f"\n{self.RED}[Error]{self.RESET} No microphone hardware found.")
            return "none"
        except Exception as e:
            if not in_standby:
                print(f"\n{self.RED}[Error]{self.RESET} Audio input failure: {e}")
            return "none"

    def execute_command(self, query):
        """Executes the interpreted text query."""
        if query == "none" or not query:
            return

        # 1. Wikipedia Search (e.g., "wikipedia iron man")
        if 'wikipedia' in query:
            self.speak("Searching Wikipedia...")
            query = query.replace("wikipedia", "").strip()
            try:
                results = wikipedia.summary(query, sentences=2)
                self.speak("According to Wikipedia:")
                self.speak(results)
            except Exception:
                self.speak("I could not find any definitive results for that query.")

        # 2. Web Controls (e.g., "open youtube")
        elif 'open youtube' in query:
            self.speak("Opening YouTube.")
            webbrowser.open("https://youtube.com")
            
        elif 'open google' in query:
            self.speak("Opening Google.")
            webbrowser.open("https://google.com")

        elif 'open stackoverflow' in query:
            self.speak("Opening StackOverflow.")
            webbrowser.open("https://stackoverflow.com")

        elif 'search for' in query or 'google search' in query:
            search_term = query.replace("search for", "").replace("google search", "").strip()
            self.speak(f"Searching Google for {search_term}")
            webbrowser.open(f"https://www.google.com/search?q={search_term}")

        # 3. System Commands (e.g., "open notepad")
        elif 'open notepad' in query:
            self.speak("Opening Notepad.")
            if os.name == 'nt':
                subprocess.Popen('notepad.exe')

        elif 'open calculator' in query:
            self.speak("Opening Calculator.")
            if os.name == 'nt':
                subprocess.Popen('calc.exe')

        elif 'time' in query:
            now = datetime.datetime.now().strftime("%I:%M %p")
            self.speak(f"The current time is {now}")

        elif 'status' in query or 'system status' in query:
            os_name = platform.system()
            self.speak(f"System is running {os_name}. Hardware architecture is {platform.machine()}. All systems are 100 percent operational.")

        # --- ADVANCED CAPABILITIES ---
        elif 'joke' in query:
            joke = pyjokes.get_joke()
            self.speak(joke)
            
        elif 'screenshot' in query:
            self.speak("Taking a screenshot, sir.")
            img = ImageGrab.grab()
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            filepath = os.path.join(os.path.expanduser('~'), 'Pictures', f'jarvis_screenshot_{timestamp}.png')
            img.save(filepath)
            self.speak("Screenshot saved to your Pictures folder.")
            
        elif 'battery' in query or 'power' in query:
            battery = psutil.sensors_battery()
            if battery:
                percent = battery.percent
                status = "plugged in and charging" if battery.power_plugged else "running on battery power"
                self.speak(f"Sir, the system is at {percent} percent battery and is {status}.")
            else:
                self.speak("Sir, I could not detect a battery. This might be a desktop system.")
                
        elif 'cpu' in query or 'memory' in query:
            cpu = psutil.cpu_percent(interval=0.5)
            ram = psutil.virtual_memory().percent
            self.speak(f"CPU is at {cpu} percent utilization. Memory is at {ram} percent.")
            
        elif 'lock windows' in query or 'lock the system' in query or 'lock my computer' in query:
            self.speak("Locking the operating system.")
            if os.name == 'nt':
                ctypes.windll.user32.LockWorkStation()
                
        elif 'play' in query and 'youtube' in query:
            song = query.replace('play', '').replace('on youtube', '').strip()
            self.speak(f"Playing {song} on YouTube.")
            webbrowser.open(f"https://www.youtube.com/results?search_query={song}")

        # --- COMPUTER CONTROL MODULE (HANDS FREE) ---
        elif query.startswith('click '):
            target = query.replace('click ', '').strip()
            
            if not self.vision_model:
                self.speak("Sir, my Vision AI is off. Please paste your Gemini API key into my code.")
                return
                
            self.speak(f"Using Computer Vision to locate {target}...")
            img = ImageGrab.grab()
            screen_width, screen_height = img.size
            prompt = f"Look at this screenshot. I need to click on '{target}'. Find it and return its bounding box coordinates as [ymin, xmin, ymax, xmax] scaled 0 to 1000. Reply ONLY with the array like [100, 200, 150, 250]."
            
            try:
                print(f"{self.CYAN}[Vision AI] Analyzing screen frame...{self.RESET}")
                # Analyze the screenshot using Gemini Flash Vision
                response = self.vision_model.generate_content([prompt, img])
                text_response = response.text.strip()
                
                # Parse the [ymin, xmin, ymax, xmax] output
                import re
                match = re.search(r'\[\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\]', text_response)
                if match:
                    ymin, xmin, ymax, xmax = map(int, match.groups())
                    # Convert normal scaled coordinates (0-1000) into actual pixel coordinates
                    center_y = ((ymin + ymax) / 2) / 1000.0 * screen_height
                    center_x = ((xmin + xmax) / 2) / 1000.0 * screen_width
                    
                    self.speak("Target locked. Engaging.")
                    # Move the mouse smoothly to the target and click it
                    pyautogui.moveTo(center_x, center_y, duration=0.8)
                    pyautogui.click()
                else:
                    self.speak(f"I could not clearly identify {target} on the screen.")
                    print(f"[Vision AI Result string]: {text_response}")
            except Exception as e:
                self.speak("My vision system encountered a critical error.")
                print(f"[Vision Error] {e}")

        elif query.startswith('type '):
            text = query.replace('type ', '', 1).strip()
            self.speak(f"Typing that for you.")
            pyautogui.write(text, interval=0.05)
            
        elif 'press enter' in query or 'hit enter' in query:
            self.speak("Pressing enter.")
            pyautogui.press('enter')
            
        elif 'scroll down' in query:
            self.speak("Scrolling down.")
            pyautogui.scroll(-800)
            
        elif 'scroll up' in query:
            self.speak("Scrolling up.")
            pyautogui.scroll(800)
            
        elif 'next slide' in query or 'next page' in query:
            print(f"{self.CYAN}[SILENT] Next Slide{self.RESET}")
            pyautogui.press('right')
            
        elif 'previous slide' in query or 'previous page' in query or 'go back' in query:
            print(f"{self.CYAN}[SILENT] Previous Slide{self.RESET}")
            pyautogui.press('left')
            
        elif 'switch window' in query or 'change window' in query:
            self.speak("Switching focus.")
            pyautogui.hotkey('alt', 'tab')
            
        elif 'close window' in query or 'close this' in query:
            self.speak("Closing current window.")
            pyautogui.hotkey('alt', 'f4')
            
        elif 'minimize window' in query:
            self.speak("Minimizing window.")
            pyautogui.hotkey('win', 'down')
            
        elif 'maximize window' in query:
            self.speak("Maximizing window.")
            pyautogui.hotkey('win', 'up')

        elif 'what is on my screen' in query or 'analyze screen' in query or 'read this to me' in query:
            if not self.vision_model:
                self.speak("Sir, my Vision AI is offline. Please configure my API key.")
                return
            self.speak("Scanning the screen.")
            img = ImageGrab.grab()
            try:
                print(f"{self.CYAN}[Vision] Describing screen...{self.RESET}")
                prompt = "You are JARVIS. Describe exactly what is present on this screen in 2-3 concise conversational sentences."
                response = self.vision_model.generate_content([prompt, img])
                self.speak(response.text.strip())
            except Exception as e:
                self.speak("I encountered an error analyzing the screen.")
                print(f"[Vision Error]: {e}")

        # Drive Search Command
        elif 'from my drive' in query or 'on my drive' in query or ('drive' in query and any(w in query for w in ['find', 'get', 'open', 'search'])):
            if query in ['open drive', 'open my drive', 'open google drive']:
                self.speak("Opening Google Drive.")
                webbrowser.open("https://drive.google.com/")
                return
                
            # Basic parsing to extract what to search
            search_term = query.replace("find", "").replace("get", "").replace("file", "").replace("from my drive", "").replace("on my drive", "").replace("search for", "").replace("open", "").replace("my drive", "").replace("drive", "").strip()
            
            if not search_term:
                self.speak("Please specify which file you want me to find on your drive.")
                return
                
            self.speak(f"Accessing personal drive for: {search_term}")
            files = self.drive.search_file(search_term)
            if not files:
                self.speak("I could not find any matching files on your drive.")
            else:
                self.speak(f"Found {len(files)} matching files. Handling the best match.")
                best_match = files[0]
                result = self.drive.open_or_download(best_match)
                self.speak(result)

        # Catch-all for "Open [Anything]"
        elif query.startswith('open'):
            target = query.replace('open', '').strip()
            self.speak(f"Searching the web for {target}.")
            webbrowser.open(f"https://www.google.com/search?q={target}")

        else:
            # True Agentic AI Fallback
            if not self.vision_model:
                self.speak("My AI core is offline. Please configure my Gemini API key.")
                return
                
            self.speak("Processing custom request...")
            
            error_history = ""
            for attempt in range(3):
                prompt = f"""You are J.A.R.V.I.S, an advanced Windows PC automation AI. 
The user commanded: "{query}"

If this is a question or request for info, reply with a short conversational answer (1-2 sentences). Do not use markdown.
If this requires a computer action (creating folders, running scripts, controlling OS, math, web browsing, etc.), output ONLY valid Python 3 code to perform the exact task.
Tools available inside the code:
- You have access to `self.speak("text")` to talk to the user. Use it throughout the script to explain steps.
- Standard modules available: os, subprocess, requests, pyautogui, urllib, ctypes.
- ImageGrab.grab() for taking screenshots in the code.
Code Rules:
1. Wrap the Python code in ```python ... ```
2. The code runs inside the JARVIS class, so `self` is available.
3. Code must run silently without requiring `input()`.
{error_history}"""
                try:
                    import re
                    if attempt == 0:
                        print(f"{self.CYAN}[Brain] Requesting action plan from Gemini...{self.RESET}")
                    else:
                        print(f"{self.CYAN}[Brain] Attempt {attempt+1}: Requesting fix from Gemini...{self.RESET}")
                        
                    agent_model = genai.GenerativeModel('gemini-1.0-pro')
                    response = agent_model.generate_content(prompt)
                    output = response.text.strip()
                    
                    if "```python" in output:
                        code_match = re.search(r'```python\n(.*?)\n```', output, re.DOTALL)
                        if code_match:
                            code = code_match.group(1).strip()
                            if attempt == 0: self.speak("Executing generated subroutine.")
                            print(f"{self.YELLOW}[Executing AI Code]{self.RESET}\n{code}")
                            try:
                                exec(code, globals(), locals())
                                self.speak("Task complete.")
                                break # Success!
                            except Exception as e:
                                error_msg = str(e)
                                print(f"[Exec Error]: {error_msg}")
                                error_history = f"\n\nERROR IN PREVIOUS CODE ATTEMPT:\nThe previous code failed with error: {error_msg}\nPlease write a corrected version of the code that avoids this error."
                                if attempt < 2:
                                    self.speak("Code execution failed. Running self-correction protocol.")
                                else:
                                    self.speak("I encountered an unrecoverable error attempting to perform that task.")
                    else:
                        # It's a normal conversational answer
                        clean_text = output.replace('*', '').replace('#', '')
                        print(f"\n{self.CYAN}[Jarvis Answer] {clean_text}{self.RESET}")
                        self.speak(clean_text)
                        break
                        
                except Exception as e:
                    self.speak("My AI core encountered a network error.")
                    print(f"[Gemini Error]: {e}")
                    break

    def run(self):
        self.print_art()
        print(f"\n{self.CYAN}System Initialized. Entering Standby Mode.{self.RESET}")
        
        self.is_active = False 
        
        while True:
            try:
                if not self.is_active:
                    # TRUE STANDBY MODE
                    query = self.take_voice_command(in_standby=True)
                    if "activate jarvis system" in query or "wake up jarvis" in query or "start jarvis" in query:
                        print(f"\n{self.GREEN}[Wake Word Detected! Booting Systems...]{self.RESET}")
                        self.is_active = True
                        self.greet()
                        
                else:
                    # CONVERSATIONAL ACTIVE MODE
                    query = self.take_voice_command(in_standby=False)
                    if query == "none":
                        continue
                        
                    # Handle sleep transition gracefully
                    if "sleep" in query or "go to sleep" in query or "standby" in query or "stop listening" in query:
                        self.speak("Going back into standby mode. I'll be here if you need me.")
                        self.is_active = False
                        
                    # Hard Exit Command
                    elif "exit system" in query or "shutdown entirely" in query:
                        self.speak("Shutting down primary systems. Goodbye, sir.")
                        sys.exit(0)
                        
                    else:
                        # Perform requested voice command seamlessly
                        self.execute_command(query)
                    
            except KeyboardInterrupt:
                print(f"\n\n{self.RED}Emergency shutdown initiated. Goodbye.{self.RESET}")
                break
            except EOFError:
                break

if __name__ == "__main__":
    cli = JarvisAssist()
    if len(sys.argv) > 1:
        command = sys.argv[1]
        print(f"\\n{cli.CYAN}[Executing Seamless Command]{cli.RESET} {command}")
        cli.execute_command(command)
    else:
        cli.run()
