# >>> ResidentialRoute Apple Terminal >>>
if [[ ${TERM_PROGRAM-} == Apple_Terminal && -o login && ${RESIDENTIAL_ZSH_STARTED-} != 1 ]]; then
  if (( ${+ZSH_EXECUTION_STRING} )); then
    # Terminal may start Finder .command files with zsh -ilc or -lc.
    if [[ -o interactive ]]; then
      exec "$HOME/.local/bin/residential-zsh" -ilc "$ZSH_EXECUTION_STRING" "$0" "$@"
    else
      exec "$HOME/.local/bin/residential-zsh" -lc "$ZSH_EXECUTION_STRING" "$0" "$@"
    fi
  elif [[ -o interactive ]]; then
    exec "$HOME/.local/bin/residential-zsh" -il
  else
    print -ru2 -- '已停止：无法识别此 Terminal 登录方式。'
  fi
  exit 126
fi
# <<< ResidentialRoute Apple Terminal <<<
