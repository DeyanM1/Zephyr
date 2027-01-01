# Notes


https://patorjk.com/software/taag/#p=display&f=ANSI%20Shadow&t=Zephyr%0A
https://convertio.co/txt-png/
https://github.com/user-attachments/assets/621614f4-354e-4368-832e-184b75503e86

* Build .zim documentation:
```bash
mkdocs serve

docker run \
--network host \
  -v $(pwd)/docs:/output \
  ghcr.io/openzim/zimit \
    zimit \
      --seeds http://localhost:8000/Zephyr \
      --name ZephyrDocs.zim \
      --title "Zephyr Documentation" \
      --creator "DeyanM1" \
      --publisher "DeyanM1" \
      --lang "en" \
      --description "Full documentation of the Zephyr programming Language by DeyanM1"
```
