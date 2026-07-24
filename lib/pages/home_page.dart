import 'package:flutter/material.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("SafeLink"),
        centerTitle: true,
      ),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.security, size: 90),
            const SizedBox(height: 20),

            const Text(
              "Willkommen bei SafeLink",
              style: TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 40),

            ElevatedButton(
              onPressed: () {
                Navigator.pushNamed(context, "/login");
              },
              child: const Text("Login"),
            ),

            const SizedBox(height: 15),

            OutlinedButton(
              onPressed: () {
                Navigator.pushNamed(context, "/register");
              },
              child: const Text("Registrieren"),
            ),
          ],
        ),
      ),
    );
  }
}