# Sneakify
3D custom sneaker store. Logic in C++17 (compiled to WebAssembly), 3D with three.js, orders in Firebase.

## Folders
core/ C++ classes and console app · web/ pages, components, 3D model · firebase/ security rules · tools/ Blender export and WASM build

## Where the OOP concepts are (core/sneakify.hpp)
| Concept | Where |
|---|---|
| Classes and objects | ClassicSneaker, Order, Studio |
| Inheritance | Product > Sneaker > Classic / Street / Knit |
| Polymorphism, virtual | price(), edition(), craftFee() through base pointers |
| Pure virtual, abstract class | Product, Sneaker |
| Encapsulation | private options, colours, size with validating setters |
| Abstract data type | IStack<T> / VectorStack<T> (undo, redo) |
| Static member | Product::created_ |
| Reusability | same classes in website (api.cpp) and console app (main.cpp) |
| Exception handling | AppError hierarchy, try/catch in api.cpp and main.cpp |

## Run
    cd web && python -m http.server 8000      (open http://localhost:8000)
    Footer text: web/js/config.js (FOOTER)
    g++ -std=c++17 core/main.cpp -o sneakify  (console app)
    sh tools/build_wasm.sh                    (only after editing C++; needs Emscripten)
