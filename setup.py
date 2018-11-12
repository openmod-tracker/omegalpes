#! usr/bin/env python3
#  -*- coding: utf-8 -*-

from setuptools import setup, find_packages


setup(

    name='omegalpes',
    # version=omegalpes.__version__,
    packages=find_packages(),
    author="M. BRUGERON, B. DELINCHANT, S. HODENCQ, Y. MARECHAL, L. MORRIET, "
           "C. PAJOT, F. WURTZ",
    # TODO: add the email adress
    # author_email='',
    description="OMEGAlpes is a linear energy systems modelling library",
    long_description=open('README.md').read(),
    install_requires=[
        "PuLP >= 1.6.8",
        "Matplotlib >= 2.2.2, <3.1",
        "Numpy >= 1.14.2, <1.16",
        "Pandas >= 0.22.0, <0.24"
    ],
    include_package_data=True,

    classifiers=[
        "Programming Language :: Python",
        "License :: ",
        "Programming Language :: Python :: 3.6",
        "Topic :: Energy modelling",
    ],

)
