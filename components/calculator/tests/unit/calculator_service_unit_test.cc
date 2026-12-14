#include <gtest/gtest.h>

#include <stdexcept>

#include "calculator/calculator_service.h"

namespace demo::calculator {

TEST(CalculatorServiceTest, AddTwoValues) {
  ::testing::Test::RecordProperty("lobster-tracing",
                                  "CalculatorRequirements.COMP_001");
  ::testing::Test::RecordProperty("given", "two numeric operands");
  ::testing::Test::RecordProperty("when", "the add operation is requested");
  ::testing::Test::RecordProperty("then", "the sum is returned");
  CalculatorService calculator;
  EXPECT_DOUBLE_EQ(calculator.Add(2.0, 3.0), 5.0);
  EXPECT_DOUBLE_EQ(calculator.Add(-1.0, 1.0), 0.0);
  EXPECT_DOUBLE_EQ(calculator.Add(0.0, 0.0), 0.0);
}

TEST(CalculatorServiceTest, AddThreeValues) {
  ::testing::Test::RecordProperty("lobster-tracing",
                                  "CalculatorRequirements.COMP_001");
  ::testing::Test::RecordProperty("given", "three numeric operands");
  ::testing::Test::RecordProperty("when", "the add operation is requested");
  ::testing::Test::RecordProperty("then", "the sum is returned");
  CalculatorService calculator;
  EXPECT_DOUBLE_EQ(calculator.Add(1.0, 2.0, 3.0), 6.0);
  EXPECT_DOUBLE_EQ(calculator.Add(-1.0, 0.0, 1.0), 0.0);
}

TEST(CalculatorServiceTest, Subtract) {
  ::testing::Test::RecordProperty("lobster-tracing",
                                  "CalculatorRequirements.COMP_001");
  ::testing::Test::RecordProperty(
      "given", "two numeric operands where the left operand is greater");
  ::testing::Test::RecordProperty("when",
                                  "the subtract operation is requested");
  ::testing::Test::RecordProperty("then", "the difference is returned");
  CalculatorService calculator;
  EXPECT_DOUBLE_EQ(calculator.Subtract(10.0, 4.0), 6.0);
  EXPECT_DOUBLE_EQ(calculator.Subtract(0.0, 5.0), -5.0);
}

TEST(CalculatorServiceTest, Multiply) {
  ::testing::Test::RecordProperty("lobster-tracing",
                                  "CalculatorRequirements.COMP_001");
  ::testing::Test::RecordProperty("given", "two numeric operands");
  ::testing::Test::RecordProperty("when",
                                  "the multiply operation is requested");
  ::testing::Test::RecordProperty("then", "the product is returned");
  CalculatorService calculator;
  EXPECT_DOUBLE_EQ(calculator.Multiply(3.0, 4.0), 12.0);
  EXPECT_DOUBLE_EQ(calculator.Multiply(-2.0, 5.0), -10.0);
  EXPECT_DOUBLE_EQ(calculator.Multiply(0.0, 100.0), 0.0);
}

TEST(CalculatorServiceTest, Divide) {
  ::testing::Test::RecordProperty("lobster-tracing",
                                  "CalculatorRequirements.COMP_001");
  ::testing::Test::RecordProperty("given",
                                  "a non-zero divisor and a numeric dividend");
  ::testing::Test::RecordProperty("when", "the divide operation is requested");
  ::testing::Test::RecordProperty("then", "the quotient is returned");
  CalculatorService calculator;
  EXPECT_DOUBLE_EQ(calculator.Divide(10.0, 2.0), 5.0);
  EXPECT_DOUBLE_EQ(calculator.Divide(-9.0, 3.0), -3.0);
}

TEST(CalculatorServiceTest, DivideByZeroThrows) {
  ::testing::Test::RecordProperty("lobster-tracing",
                                  "CalculatorRequirements.COMP_002");
  ::testing::Test::RecordProperty("given",
                                  "a zero divisor and a numeric dividend");
  ::testing::Test::RecordProperty("when", "the divide operation is requested");
  ::testing::Test::RecordProperty("then", "std::invalid_argument is thrown");
  CalculatorService calculator;
  EXPECT_THROW(calculator.Divide(1.0, 0.0), std::invalid_argument);
  EXPECT_THROW(calculator.Divide(1.0, -0.0), std::invalid_argument);
}

}  // namespace demo::calculator