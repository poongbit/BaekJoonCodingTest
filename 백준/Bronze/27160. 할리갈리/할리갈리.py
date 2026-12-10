import sys

input = sys.stdin.readline

T = int(input())

fruit = {"STRAWBERRY":0,"BANANA":0, "LIME":0, "PLUM":0}

bell = False

for i in range(T):
    name,count = input().split()

    fruit[name] += int(count)



for name, count in fruit.items():
    if count == 5:
        bell = True
        break

if bell:
    print('YES')

else:
    print('NO')


    