#!/usr/bin/env bash

yt-dlp --no-config --skip-download \
  --print-to-file 'Source: %(webpage_url)s' '%(title)s.txt' \
  --print-to-file 'Title: %(title)s' '%(title)s.txt' \
  --print-to-file 'Author: %(uploader)s' '%(title)s.txt' \
  --print-to-file 'Description: %(description)s' '%(title)s.txt' \
  "$@"
