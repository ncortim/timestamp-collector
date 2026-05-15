#!/bin/bash
#title           :build.sh
#description     :This script fulfills 2 functions:
#                :1. build docker image locally and sets a new tag for "testing"
#                :image
#                :2. create docker image locally
#author          :ncortim
#date            :2026-05-15
#version         :0.1
#usage           :bash build.sh
#                :./build.sh
#dependecies     : 
#==============================================================================

# exit on error
set -e

# function to remove all directories and files when wheel file was 
# created
# function cleanup_and_exit
function cleanup
{
    # remove all wheel-files from dockersetup directory
    rm -rf {./dockersetup/main.py,./dockersetup/dist,./dist}

    # exit 0
}

# clean up local directory for possible existent dist and code files
cleanup

# exits if python3.14 is not installed or default version 
if ! hash python3.14; then
    echo -e "\n##############################################################"
    echo "python3.14 is not installed"
    echo -e "##############################################################\n"
    exit 1
fi

# install with uv
uv sync
# create wheel file
uv build

IMAGE_TAG=$(uv version --short)

WHL_FILE=$(find ./dist -maxdepth 1 -type f -iname "*.whl")

if [[ -n "${WHL_FILE}" ]]
then
    # WHL_FILENAME=$(basename ${WHL_FILE})
    
    rsync -a ./dist dockersetup/
    # rsync -a ./src/main.py dockersetup/
    # rsync -a .env dockersetup/
    cd ./dockersetup

    # build docker image
    docker image build --no-cache -t timestamps-api:${IMAGE_TAG} --build-arg WHL_FILENAME=${WHL_FILE} .
    echo -e "\n##############################################################"
    echo "docker image(testing) was built successfully"
    echo -e "##############################################################\n"

    cd ..
else
    echo -e "\n##############################################################"
    echo "no wheel file found"
    echo -e "##############################################################\n"
fi


# clean up local directory
# cleanup_and_exit
cleanup
