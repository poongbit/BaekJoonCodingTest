import sys
input = sys.stdin.readline

number = int(input())


for i in range(number,0,-1):
    print('*' * i)