@echo off
title Django Server Starter
cd "C:\CRM"
call C:\Users\Admin\AppData\Local\Programs\Python\Python313\Scripts
python manage.py runserver 192.168.1.4:8000
pause




@REM # Task Scheduler Setup for Django Auto-Start

@REM I'll create a batch file that you can use with Windows Task Scheduler to automatically start your Django server when your PC boots.

@REM ## Batch File Creation

@REM First, let's create a properly formatted batch file for your Django project:

@REM ```batch
@REM @echo off
@REM REM Batch file to automatically start Django server on system startup
@REM REM File: start_django_autostart.bat

@REM REM Navigate to your Django project directory
@REM cd "C:\Users\Ganesh M\Desktop\sample\Scripts\CRM\CRM (2) (1)"

@REM REM Activate the virtual environment
@REM call ..\..\..\venv\Scripts\activate

@REM REM Start the Django development server
@REM echo Starting Django server on 192.168.0.45:8000...
@REM python manage.py runserver 192.168.0.45:8000

@REM REM Keep the window open to see any error messages
@REM pause
@REM ```

@REM ## Task Scheduler Setup Instructions

@REM Follow these steps to configure Task Scheduler to run this batch file automatically:

@REM 1. **Save the batch file**:
@REM    - Create a new text file
@REM    - Paste the batch script above
@REM    - Save it as `start_django_autostart.bat` in a convenient location

@REM 2. **Open Task Scheduler**:
@REM    - Press `Win + R`, type `taskschd.msc`, and press Enter

@REM 3. **Create a new task**:
@REM    - Click "Create Task" in the right-hand panel
@REM    - Name: "Start Django Server"
@REM    - Description: "Automatically start Django development server on boot"
@REM    - Check "Run whether user is logged on or not"
@REM    - Check "Run with highest privileges"

@REM 4. **Configure the trigger**:
@REM    - Go to the Triggers tab
@REM    - Click "New"
@REM    - Begin the task: "At startup"
@REM    - Click OK

@REM 5. **Configure the action**:
@REM    - Go to the Actions tab
@REM    - Click "New"
@REM    - Action: "Start a program"
@REM    - Program/script: Browse to select your `start_django_autostart.bat` file
@REM    - Click OK

@REM 6. **Configure conditions** (optional):
@REM    - Go to the Conditions tab
@REM    - Uncheck "Start the task only if the computer is on AC power" if you want it to run on battery

@REM 7. **Click OK** to save the task

@REM ## Alternative: Simple Batch File for Manual Execution

@REM If you prefer to just run the batch file manually, here's a simpler version:

@REM ```batch
@REM @echo off
@REM title Django Server Starter
@REM cd "C:\Users\Ganesh M\Desktop\sample\Scripts\CRM\CRM (2) (1)"
@REM call ..\..\..\venv\Scripts\activate
@REM python manage.py runserver 192.168.0.45:8000
@REM pause
@REM ```

@REM ## Important Notes

@REM 1. Make sure your virtual environment path is correct
@REM 2. Ensure your IP address (192.168.0.45) is static or reserved in your router
@REM 3. The server will only be accessible when your PC is on the same network
@REM 4. For production use, consider using a proper WSGI server instead of the development server

@REM Would you like me to explain any part of this setup in more detail?