# Zephyr CLI


import sys
from pathlib import Path
from typing import Annotated

import typer

from zephyr.functions import (
    ActiveVars,
    ZBase,
    ZCommand,
    ZError,
    ZFile,
    ZIndex,
    typeRegistry,
)
from zephyr.main import compiler, execute, lexer

app = typer.Typer(help="Compile and execute Zephyr files", context_settings={"help_option_names": ["-h", "--help"]})

def zcli():
    zfile = ZFile(Path(".temp.zph"))
    zfile.zphPath.open("w")

    cmd = ZCommand(-1, "", "", "", [""])
    activeVars: ActiveVars = {}
    activeVars.update({"__": typeRegistry["__"](ZCommand(0, "__", ZBase.define, "", [""]), activeVars, zfile)})
    index: ZIndex = 0
    
    while True:
        try:
            rawCMD = input(">-->> ")


            if rawCMD.strip().lower() == "exit":
                try:
                    zfile.zphPath.unlink()
                    zfile.zsrcPath.unlink()
                except FileNotFoundError:
                    pass
                print("Exiting...")
                sys.exit()
            
            
            with zfile.zphPath.open(mode="a", encoding="utf-8") as f:
                rawCMD += "\n"
                f.write(rawCMD)


            ZCommandData = lexer(zfile)

            cmd: ZCommand = ZCommandData[-1]
            activeVars, index = execute(cmd, activeVars, index)
                    
            
        except ZError as e:
            lines = zfile.zphPath.read_text().splitlines()
            zfile.zphPath.write_text("\n".join(lines[:-1] if len(lines) > 1 else []) + "\n")
            e.process(cmd, zfile, False)
        
        except (KeyboardInterrupt, EOFError):
            print("\nExiting...")
            sys.exit()

@app.command()
def main(filename: Annotated[Path|None, typer.Argument(exists=True, dir_okay=False)] = None):   
    if filename:
        # Validate file
        if filename.suffix != ".zph":
            raise FileNotFoundError(f"{filename} is not a zph file")
        
        zfile = ZFile(filename)


        ### RUN ###

        lexer(zfile)
        compiler(zfile)

    else:
        zcli()

def start():
    app()

if __name__ == "__main__":
    start()
