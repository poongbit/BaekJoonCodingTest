import sys

input = sys.stdin.readline

requiring = 900 + 60 + 600 + 170 + 160 + 110

money = int(input())

result = money // requiring

print(result)