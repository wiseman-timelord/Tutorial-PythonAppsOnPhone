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
A. Run Termux from the new shortcut.
B-i. To install Python 3.12 (advised), run "pkg update", then "pkg install tur-repo", then "pkg install python3.12".
B-ii. run the command, "apk install python" (for the latest version) or "apk install python 3_##" (install a specific version, specify the number. It may be 3.## not 3_## (where ## is the subversion, ie 12).

```
4. The app you intend to use must, fit the python version AND runs on linux without too many non-phone hardware/software requirements, if this is the case, then...
```
A. Copy the python program to the phone. if you connect via usb to a computer, and created a folder in an appropriate location, ie "This PC\Your Phone\Internal shared storage\Applications\SomeFolder.
B. Load Termux, and allow Termux access to the files on your phone with "termux-setup-files" (if you havent already).
C. Copy the files from SomeFolder to the appropriate directory in Termux. We would use commands such as...

echo $HOME
mkdir -p ~/YourApp
cp -a /storage/emulated/0/Applications/YourApp/. ~/YourApp/
cd ~/YourApp
```
5. Running the app...
```
A. My programs will run like "bash .\programName.sh", they will have a bash launcher, but if its a direct run of a python script for some other app then possibly "python someFile.py". In my programs, I will be including a option to put a icon on the phone-desktop for easy launch.
```

### Notation
- currently 28/11/2026 I would set a version of Python 3.12 when you install it, because some things are not available in Python 3.14, in-fact it stopped my programming project dead, and I had to revert to 3_12 after, so check these things.
- Running python on a phone is all new to me, though I will be updating this guide until I have a working App. This advice is tested on a LineageOS (android alt) phone.  
