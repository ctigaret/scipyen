# Miniforge installation on Windows machines
2026-12-01 09:56:02

**WARNINGS**: 

* below, any text between "backticks" is a command that you must enter verbatim at the command prompt - **WITHOUT THE BACKTICKS** !!!
* Python commands are **CASE-SENSITIVE** i.e., `MyVariable` and `myVariable` are NOT the same thing.
* For all the instructions below make sure your files (either downloaded or created during the installation, e.g. environment files and directories) will reside on a **local** directory on **your** device. *Avoid using folders shared "on the cloud"
* File and folder with names beginning with a dot (`.`) are by default invisible to the file namager. In this case you should confiure the file manager to reveal "hidden"
* Configure the file manager to reveal file extensions, so that there will be no confusion around file names and types.


## If you do NOT have miniforge (for upgrading, see below)

1. Launch a browser and navigate to `https://conda-forge.org/download/`
2. Download the latest stable release for Windows: `Miniforge3-Windows-x86\_64.exe`
3. Launch the downloaded installer (e.g., use the file manager to navigate to the download location, double-click on the above executable file -> this launches the installation dialog)
4. Agree with the license
5. **Install for "Just me" !!!**
6. Accept the proposed location
7. Accept the suggestions
8. Click Install

## Upgrading miniforge
This should be done **ONLY** if you have a version of Miniforge older that 26.9.

1. Navigate to your home directory and remove `.conda`, `.mamba`, and `.local\share\mamba` folders

**NOTE**: The names start with a dot (`.`), hence they may not be visible. In this case, configure the file manager to reveal "hidden" files

**WARNING**: DO NOT remove all the `.local` folder, just the subfolder `.local\share\mamba` 

# Create a virtual python environment for Scipyen

## Preamble
You need to decide:
* the name and location of the environment; I recommend calling it simply `scipyenv` and locate it on your local disk (e.g. `c:\scipyenv` or `e:\scipyenv`)

## Launch miniforge
1. From the start menu, open a miniforge prompt. If icon is not showing, just type "miniforge" in the search field in Windows start menu. Once found you can make a shortcut to the start menu ("Pin to Start"), on Desktop or on the Taskbar. 
2. Once launched, you will be presented with the `miniforge` command window; by default, this uses a default environment named "`base`" (explicitly indicated at the prompt).

## Clone scipyen repository - NOTE this is for end-users ONLY, not developers!
1. Navigate to a location on the **local** file system, e.g. `c:\Users\<your_user_name>`
2. Clone the repository, e.g.: `gh repo clone ctigaret/scipyen`
3. The scipyen repo will be `c:\Users\<your_user_name>\scipyen`

## Create an envionment for Scipyen
1. At the miniforge prompt cd to the scipyen repository (e.g. `cd c:\Users\<your_user_name>\scipyenv`)
2. This will create an evironment at `c:\Users\<your_user_name>\scipyenv`: 

    `mamba -vvv create --use-uv --yes --prefix c:\Users\<your_user_name>\scipyenv --file mambaprojects\win32\scipyenv.yml`

3. Restart miniforge prompt and activate the new environment:

    `mamba activate c:\Users\<your_user_name>\scipyenv`
    
4. CD to whee your scipyen clone is
    
    `cd c:\Users\<your_user_name>\scipyen`

4. Start package installation:

    `mamba -vvv install --yes --use-uv --file mambaprojects\win32\conda-forge-packages.txt`

5. Install additional packaged from PyPI:

    `uv pip install -r mambaprojects\win32\pip-packages.txt`

6. Install custom console styles

    `cd src\scipyen\gui\scipyen_console_styles`

    `uv pip install .`

# Launching Scipyen

1. Launch the miniforge prompt
2. Activate the `scipyenv` environment:

    `mamba activate c:\Users\<your_user_name>\scipyenv`

3. Change directory to the scipyen repository

    `cd c:\Users\<your_user_name>\scipyen`
    
4. run `scipyen`


    

