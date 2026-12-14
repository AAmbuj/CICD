#include <exception>
#include <iostream>

#include "calculator/calculator_service.h"

int main() try {
  demo::calculator::CalculatorService calculator;

  const double a = 10.0;
  const double b = 5.0;
  const double c = 2.0;

  std::cout << "Calculator Demo:" << '\n';
  std::cout << a << " + " << b << " = " << calculator.Add(a, b) << '\n';
  std::cout << a << " + " << b << " + " << c << " = "
            << calculator.Add(a, b, c) << '\n';
  std::cout << a << " - " << b << " = " << calculator.Subtract(a, b)
            << '\n';
  std::cout << a << " * " << b << " = " << calculator.Multiply(a, b)
            << '\n';
  std::cout << a << " / " << b << " = " << calculator.Divide(a, b)
            << '\n';

  return 0;
} catch (const std::exception& ex) {
  std::cerr << "Error: " << ex.what() << '\n';
  return 1;
} catch (...) {
  std::cerr << "Error: unknown exception" << '\n';
  return 1;
}
