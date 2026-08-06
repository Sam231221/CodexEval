import sys


def main() -> None:
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return

    n = data[0]
    a = data[1:1 + n]

    for i in range(n - 2):
        if a[i] == a[i + 1] == a[i + 2]:
            print("Yes")
            return

    print("No")


if __name__ == "__main__":
    main()
