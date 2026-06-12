#!/bin/bash
echo "============================"
echo " ربات جستجوی کار - نصب"
echo "============================"
echo
echo "نصب کتابخانه‌ها..."
pip install -r requirements.txt
echo
echo "اجرای ربات..."
python main.py