#include <cmath>
#include <iostream>
#include <vector>
#include <numeric>
int main(){std::vector<double> r;double x;while(std::cin>>x)r.push_back(x);if(r.size()<20){std::cout<<"0 0";return 0;}double m=std::accumulate(r.begin(),r.end(),0.0)/r.size(),v=0;for(double a:r)v+=(a-m)*(a-m);double s=std::sqrt(v/r.size()),recent=std::accumulate(r.end()-5,r.end(),0.0)/5.0,z=s>1e-12?(recent-m)/(s/std::sqrt(5.0)):0;std::cout<<(z>0.8?1:(z< -0.8?-1:0))<<" "<<z;}