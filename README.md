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
A. Copy the python program to the phone. if you connect via usb to a computer, and created a folder in an appropriate location, ie "This PC\Your Phone\Internal shared storage\Applications\SomeFolder.
B. Load Termux, and allow Termux access to the files on your phone with "termux-setup-files" (if you havent already).
C. Copy the files from SomeFolder to the appropriate directory in Termux. We would use commands such as...

echo $HOME
mkdir -p ~/PhoneSight
cp -a /storage/emulated/0/Applications/PhoneSight/. ~/PhoneSight/
cd ~/PhoneSight
bash phonesight.sh
```
5. Running the app...
```
A. (not sure if this is required) Make whatever file you intend to run, into an executable file , with the command "chmod +X 777 yourProgram.sh".
B. My programs will run like "bash .\programName.sh", they will have a bash launcher, but if its a direct run of a python script then "python someFile.py" (this needs checking).
```
