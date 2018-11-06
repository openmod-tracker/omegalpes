OMEGAlpes Lib for linear energy systems modelling
==================================================

OMEGAlpes stands for Generation of Optimization Models As Linear Programming for Energy Systems.
OMEGAlpes aims to be an energy systems modelling tool for linear optimisation (LP, MILP).
We are happy that you will use or develop the OMEGAlpes library. 

Project Presentation
====================
Please have a look to the html presentation of the project : docs\_build\html\index.html
Just copy the link in the address bar in the folder mais folder of the library
You have access to 3 examples in order to understand how OMEGAlpes works what are the opportunites.


Installation Help
=================
You can install the library as a user of as a developer. Please follow the installation steps below.

Prerequisite
------------
Please install Pycharm or another development environment.
https://www.jetbrains.com/pycharm/

Please install Python 3.6
https://www.python.org/downloads/

Installation as a user
----------------------
Please install OMEGAlpes Lib with pip using the command prompt.
Please write the path to the Python 3.6/Lib/sites-packages directory instead of <dir>.

    pip install git+https://gricad-gitlab.univ-grenoble-alpes.fr/OptimisationQuartier/omegalpes.git 
    --target <dir>

Try the examples to understand how the OMEGAlpes Lib works
Enjoy you time using OMEGAlpes !

Installation as a developer and local branch creation
-----------------------------------------------------
1. Create a new folder in the suitable path, name it as you wish for example : OMEGAlpes
Open Pycharm
On the Pycharm window, click on "Check out from version control" then choose "Git"
A "clone repository" window open.
copy the following link into the URL corresponding area: 

    https://gricad-gitlab.univ-grenoble-alpes.fr/OptimisationQuartier/omegalpes.git

    Copy the path to the new folder created just before.

    Test if the connection to the git works and if it works click on "Clone".
If the connection does not work and if you are working with local protected network,
please try again with the wifi.

2. Once OMEGAlpes is cloned, you must be able to see the full OMEGAlpes library on Pycharm.
You also may have some warning on a yellow bar on the top of your screen.

3. First, choose or change your project interpreter.
Click on the yellow warning link or go to "File", "settings...", "Project Interpreter"
You can:
    - either select the "Python 3.6" project interpreter but you may change the version 
    of some library that you could use for another application
    - either create a virtual environment in order to avoid this problem.  
    Click on the star wheel near the project interpreter box.  Click on "add...".
    Select "New environment" if it not selected
    The location is pre-filled, if not fill it with the path of the folder as folder_path/venv
    Select "Python 3.6" as your base interpreter
    Then click on "Ok"

4. Then, install library requirements if it is not already done. In that case you should 
still have a yellow warning.
You can:
    - do it automatically cliking on the yellow bar
    - do it using pip with Pycharm on "File", "settings...", "Project Interpreter", "+",
    and choosing the required library as indicated in the Library Installation Requirements 
    part
    - do it using pip and the command promp with the following command writting the library name
    instead of <library_name>: pip install <library_name>
    If required, the command to upgrade the library XX using pip in the command prompt is: 
    pip install --upgrade XX

5. Finally, you can create your own local development branch.
By default you are on a local branch named master.
Click on "Git: master" located on the bottom write of Pycharm
Select "+ New Branch"
Name the branch as you convenience for instance "dev_your_name"

6. Do not forget to "pull" regularly to update your version of the library.
To do so, select "VCS", "Git", "Pull" and select "Origin/master" or the appropriate branch
and click on "Pull"

Enjoy your time developing OMEGAlpes!

Library Installation Requirements
---------------------------------
PuLP = 1.6.8

Matplotlib >2.2.2, <3.1

Numpy > 1.14.2, <1.16

Pandas > 0.22.0, <0.24


Authors: 
========
M. BRUGERON, B. DELINCHANT, S. HODENCQ, Y. MARECHAL, L. MORRIET, C. PAJOT, F. WURTZ


Acknowledgments:
================
Vincent Reinbold - Library For Linear Modeling of Energetic Systems : https://github.com/ReinboldV

This work has been partially supported by the CDP Eco-SESA receiving fund from the French National Research Agency in the framework of the “Investissements d’avenir” program (ANR-15-IDEX-02) and the VALOCAL project (CNRS Interdisciplinary Mission and INSIS)
The library has been developed in the Grenoble Electrical Engineering laboratory (GE2lab)


Licence
=======
This code is under the licence :


Notes
-----
This library has been tested using
- PyCharm 2018.2.4
- Python 3.6.0
- pip 18.1
- setuptools 39.1.0 
