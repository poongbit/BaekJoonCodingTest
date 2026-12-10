import sys

input = sys.stdin.readlines

first_line = input()

for item in first_line:
    # 각 원소에 대해서 [ 이 쌓이면, [이 쌓인 만큼 반대편도 나와야 함

    flag = True

    stack = []

    if item.rstrip('\n') == '.':
        break

    for letter in item:
        if letter == '(':
            stack.append('(')

        elif letter == '[':
            stack.append('[')

        elif letter == ')':

            if len(stack) == 0:
                flag = False
                break

            elif stack[-1] == '(':
                stack.pop()

            else:
                flag = False
                break

        elif letter == ']':
            if len(stack) == 0:
                flag = False
                break

            elif stack[-1] == '[':
                stack.pop()

            else:
                flag = False
                break

    
    if stack == [] and flag == True:
        print('yes')

    else:
        print('no')

        
                
