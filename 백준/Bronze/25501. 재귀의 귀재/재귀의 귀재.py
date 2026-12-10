import sys

number = int(input().strip())

def recursion(s,l,r,depth):
    if l>=r:
        return 1,depth

    elif s[l] != s[r]:
        return 0,depth

    else:
        return recursion(s,l+1,r-1,depth+1)

def isPalindrome(s):
    depth = 1
    return recursion(s,0,len(s)-1,depth)





for i in range(number):
    palindrome = str(input())

    result = isPalindrome(palindrome)

    print(f'{result[0]} {result[1]}')