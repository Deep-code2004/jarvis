import os
import time
import subprocess
import speech_recognition as sr
import psutil

def is_jarvis_running():
    for proc in psutil.process_iter(['name', 'cmdline']):
        try:
            # Check if process is python
            if proc.info.get('name') and 'python' in proc.info['name'].lower():
                cmdline = proc.info.get('cmdline')
                if cmdline:
                    # Check if jarvis.py is in the arguments and it's running without seamless commands
                    script_name = [arg for arg in cmdline if 'jarvis.py' in arg.lower()]
                    if script_name and len(cmdline) <= 2:
                        # Ensure it's not the listener itself matching by mistake, though the name is jarvis.py
                        return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return False

def launch_jarvis():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    jarvis_path = os.path.join(current_dir, "jarvis.py")
    
    if is_jarvis_running():
        print("\n[INFO] Jarvis terminal is already running.")
        return

    print("\n[SUCCESS] Wake word detected! Launching Jarvis...")
    if os.name == 'nt':
        # Launches the main jarvis interface in a fresh terminal window
        subprocess.Popen(f'start "J.A.R.V.I.S" cmd /k python "{jarvis_path}"', shell=True)

def main():
    recognizer = sr.Recognizer()
    print("=======================================")
    print("Background Listener Started.")
    print("Waiting for 'hi jarvis' or 'wake up jarvis'...")
    print("Say 'stop listening' or press Ctrl+C to exit.")
    print("=======================================")
    
    try:
        while True:
            try:
                with sr.Microphone() as source:
                    print("\nCalibrating background noise...")
                    recognizer.energy_threshold = 300
                    recognizer.dynamic_energy_threshold = True
                    recognizer.adjust_for_ambient_noise(source, duration=1.5)
                    print("Mic is active and listening...")
                    
                    while True:
                        try:
                            audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)
                            print("Processing audio...", end=" ")
                            text = recognizer.recognize_google(audio).lower()
                            print(f"--> Heard: '{text}'")
                            
                            # Exit commands
                            if "stop jarvis" in text or "stop listening" in text or "exit listener" in text:
                                print("\n[Shutting down background listener. Goodbye!]")
                                return
                            
                            # Wake commands
                            if "jarvis" in text:
                                parts = text.split("jarvis", 1)
                                command = parts[1].strip() if len(parts) > 1 else ""
                                
                                # if they said something like "jarvis open youtube", run purely in background
                                if command and command not in ["system", "wake up"]:
                                    print(f"\n[Executing Seamless Command] '{command}'")
                                    current_dir = os.path.dirname(os.path.abspath(__file__))
                                    jarvis_path = os.path.join(current_dir, "jarvis.py")
                                    if os.name == 'nt':
                                        subprocess.Popen(f'python "{jarvis_path}" "{command}"', shell=True)
                                else:
                                    # Otherwise, open the big interactive terminal
                                    launch_jarvis()
                                    
                                time.sleep(10) 
                                print("\nListening again...")
                                
                        except sr.WaitTimeoutError:
                            pass
                        except sr.UnknownValueError:
                            print("--> (Unintelligible / Background Noise)")
                        except sr.RequestError as e:
                            print(f"--> [Network Error] Could not reach Google STT.")
                            time.sleep(3)
            except Exception as e:
                print(f"\n[Microphone Error] {e}")
                time.sleep(5)
    except KeyboardInterrupt:
        print("\n\n[Shutting down background listener manually. Goodbye!]")

if __name__ == "__main__":
    main()
