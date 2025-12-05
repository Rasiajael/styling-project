def simple_interest(p,t,r):
    SI=(p*t*r)/100
    return SI

def main():
    print("===The simple interest calculator===")
    p=float(input("enter the principle amount:"))
    t=float(input("enter the time period in years:"))
    r=float(input("enter the rate of interest:"))

    SI=simple_interest(p,t,r)
    total_amount=p+SI

    print("---Payment details---")
    print(f"Principle amount  :{p:.2f}")
    print(f"Simple interest   :{SI:.2f}")
    print(f"Total amount      :{total_amount:.2f}")



main()
