#!/bin/bash

echo ""
echo "======================================================"
echo "   AutoContentBot - Linux First Time Setup"
echo "======================================================"
echo ""

# Check if python3 is installed
if ! command -v python3 &> /dev/null
then
    echo "Python3 is not installed. Please install it first:"
    echo "sudo apt update && sudo apt install python3 python3-venv python3-pip"
    exit 1
fi

echo "Setting up Python virtual environment..."
python3 -m venv .venv

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "======================================================"
echo "   Setup Complete!"
echo "======================================================"
echo ""
echo "   We recommend installing system FFmpeg if you haven't:"
echo "      sudo apt update && sudo apt install ffmpeg"
echo ""
echo "   To start the bot, simply type:"
echo "      ./run.sh"
echo ""
