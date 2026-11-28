#!/bin/sh
mkdir -p ~/.fonts && cp fonts/*.ttf ~/.fonts/ && fc-cache -f
