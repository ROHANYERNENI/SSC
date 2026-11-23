import Foundation

print("Basic Calculator")
print("Enter an expression, for example: 12 + 3")
print("Supported operators: +, -, *, /")
print("Type 'q' to quit.")

while true {
	print("> ", terminator: "")
	guard let input = readLine(), input.lowercased() != "q" else { break }

	let parts = input.split(separator: " ")
	guard parts.count == 3,
		  let left = Double(parts[0]),
		  let right = Double(parts[2]) else {
		print("Invalid input. Use: number operator number")
		continue
	}

	let operation = String(parts[1])
	let result: Double?

	switch operation {
	case "+": result = left + right
	case "-": result = left - right
	case "*": result = left * right
	case "/":
		guard right != 0 else {
			print("Cannot divide by zero.")
			continue
		}
		result = left / right
	default:
		print("Unsupported operator.")
		continue
	}

	print("Result: \(result!)")
}
