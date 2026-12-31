import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def selftest():
    from boardgame.games import CATALOG

    for cls in CATALOG:
        game = cls(9 if cls.__name__ == "GoGame" else None)
        view = game.view()
        assert view["pieces"] is not None
        if game.id == "go":
            game.suggest()
            assert game.view()["highlights"]
        moves = 0
        while moves < 4 and not game.view()["over"]:
            ok = game.ai_move("normal")
            if not ok:
                break
            moves += 1
        expert = cls(9 if cls.__name__ == "GoGame" else None)
        expert.ai_move("expert")
        print(f"ok {game.name} pieces={len(view['pieces'])} after={moves}")
    print("selftest passed")


def main():
    parser = argparse.ArgumentParser(description="棋盤遊戲大全 Python 桌面版")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        selftest()
        return
    from boardgame.app import run
    run()


if __name__ == "__main__":
    main()
