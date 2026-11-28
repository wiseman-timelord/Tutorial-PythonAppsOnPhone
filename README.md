# Tutorial - Python Apps On Android/LineageOS Phone

### Description
Here will be a tutorial on how to run SOME of, my python apps and my upcoming apps, on a mobile phone. 

### Instructions
1. Install FDroid.
```
A. Go here https://f-droid.org/?spm=a2ty_o01.29997173.0.0.78afc921sWL9zy, tap download on FDroid, and allow "Allow from this source" if it pops up.
B. Tap install on the download, grant any permissions, and allow time to install correctly.
```
2. Install Termux.
```
A. Run FDroid.
B. Locate "Termux", just those letters nothing else, and install it.
```
3. Install Python in Termux...
```
A. Run Termux.
B. run the command, "apk install python" (for the latest version) or "apk install python 3.##" (install a specific version, specify the number).
```
4. The app you intend to use must, fit the python version AND runs on linux without too many non-phone hardware/software requirements, if this is the case, then...
```
A. Copy the python program to the phone.
B. Load Termux, and allow Termux access to the files on your phone with "termux-setup-files" (if you havent already).
C. go to the appropriate directory in Termux. to go to the phone storage you would use "cd ~/storage/shared", and then for example "cd Applications" (if you connect via usb to a computer, and created a folder in an appropriate location). From testing an installer I found the correct locations to put applications for use with Termux is "Internal shared storage\Android\data\com.termux\files".
D. (not sure if this is required) Make whatever file you intend to run, into an executable file , with the command "chmod +X 777 yourProgram.sh".
E. My programs will run like "bash .\programName.sh", they will have a bash launcher, but if its a direct run of a python script then "python someFile.py" (this needs checking).
```
