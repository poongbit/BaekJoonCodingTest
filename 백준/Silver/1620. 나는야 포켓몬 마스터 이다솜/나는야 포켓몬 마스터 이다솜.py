import sys
input = sys.stdin.readline

N,M = map(int,input().split())

pokedex = {}

for i in range(1,N+1):
    name = input().strip()
    pokedex[str(i)] = name
    pokedex[name] = i


for _ in range(M):
    q = input().strip()
    print(pokedex[q])
