// Desktop console app using the same classes
#include <iostream>
#include "sneakify.hpp"
using namespace sneakify;
int main() {
    Order order;
    std::cout << "SNEAKIFY console\n";
    for (;;) {
        std::cout << "\n1 Court  2 Street  3 Knit  0 Checkout : ";
        std::string pick, size;
        if (!std::getline(std::cin, pick) || pick == "0") break;
        try {
            std::string e = pick == "1" ? "Classic" : pick == "2" ? "Street" : pick == "3" ? "Knit" : "?";
            std::cout << "EU size: "; std::getline(std::cin, size);
            auto shoe = makeSneaker("edition=" + e + ";size=" + size);
            std::cout << shoe->name() << "  Rs " << shoe->price() << " added\n";
            order.add(std::move(shoe));
        } catch (const AppError& ex) { std::cout << "Error: " << ex.what() << '\n'; }
    }
    try { std::cout << "Total: Rs " << order.total() << '\n'; }
    catch (const AppError& ex) { std::cout << ex.what() << '\n'; }
}
