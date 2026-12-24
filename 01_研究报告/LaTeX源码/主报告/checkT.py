from cmath import exp,pi
def pulse(phi,v):
 a,b=v
 return -1j*exp(-1j*phi)*b,-1j*exp(1j*phi)*a
for v in [(1,0),(0,1),(2**-.5,2**-.5)]:
 a,b=pulse(pi/8,pulse(0,v))
 g=-exp(-1j*pi/8)
 assert max(abs(a-g*v[0]),abs(b-g*exp(1j*pi/4)*v[1]))<1e-14
print('P(+X), P(+Y):',abs(a+b)**2/2,abs(a-1j*b)**2/2)
