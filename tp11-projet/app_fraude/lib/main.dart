import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() {
  runApp(const FraudeApp());
}

class FraudeApp extends StatelessWidget {
  const FraudeApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Detection de Fraude',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1E293B),
          brightness: Brightness.light,
        ),
        useMaterial3: true,
        inputDecorationTheme: InputDecorationTheme(
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
          filled: true,
          fillColor: Colors.grey.shade50,
        ),
      ),
      home: const HomePage(),
    );
  }
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  final _formKey = GlobalKey<FormState>();
  final _montantController = TextEditingController();
  final _ancienneteController = TextEditingController();
  final _freq24hController = TextEditingController();
  bool _nuit = false;

  String _apiUrl = 'http://localhost:8000';
  bool _loading = false;
  Map<String, dynamic>? _result;
  String? _error;
  bool? _apiConnected;

  @override
  void dispose() {
    _montantController.dispose();
    _ancienneteController.dispose();
    _freq24hController.dispose();
    super.dispose();
  }

  Future<void> _checkHealth() async {
    try {
      final response = await http
          .get(Uri.parse('$_apiUrl/health'))
          .timeout(const Duration(seconds: 5));
      setState(() {
        _apiConnected = response.statusCode == 200;
      });
    } catch (_) {
      setState(() {
        _apiConnected = false;
      });
    }
  }

  Future<void> _predict() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _loading = true;
      _result = null;
      _error = null;
    });

    try {
      final body = jsonEncode({
        'montant': double.parse(_montantController.text),
        'anciennete': int.parse(_ancienneteController.text),
        'freq_24h': int.parse(_freq24hController.text),
        'nuit': _nuit ? 1 : 0,
      });

      final response = await http
          .post(
            Uri.parse('$_apiUrl/predict'),
            headers: {'Content-Type': 'application/json'},
            body: body,
          )
          .timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        setState(() {
          _result = jsonDecode(response.body);
        });
      } else {
        setState(() {
          _error = 'Erreur ${response.statusCode}: ${response.body}';
        });
      }
    } catch (e) {
      setState(() {
        _error = 'Connexion impossible: $e';
      });
    } finally {
      setState(() {
        _loading = false;
      });
    }
  }

  void _loadTestCase() {
    _montantController.text = '1800';
    _ancienneteController.text = '30';
    _freq24hController.text = '4';
    setState(() {
      _nuit = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Detection de Fraude'),
        centerTitle: true,
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: _showSettingsDialog,
            tooltip: 'Parametres API',
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _buildApiStatus(),
            const SizedBox(height: 20),
            _buildForm(),
            const SizedBox(height: 20),
            if (_result != null) _buildResult(),
            if (_error != null) _buildError(),
          ],
        ),
      ),
    );
  }

  Widget _buildApiStatus() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(
              _apiConnected == null
                  ? Icons.help_outline
                  : _apiConnected!
                      ? Icons.check_circle
                      : Icons.error,
              color: _apiConnected == null
                  ? Colors.grey
                  : _apiConnected!
                      ? Colors.green
                      : Colors.red,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'API: $_apiUrl',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  Text(
                    _apiConnected == null
                        ? 'Non teste'
                        : _apiConnected!
                            ? 'Connecte'
                            : 'Hors ligne',
                    style: TextStyle(
                      fontSize: 13,
                      color: Colors.grey.shade600,
                    ),
                  ),
                ],
              ),
            ),
            TextButton(
              onPressed: _checkHealth,
              child: const Text('Tester'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildForm() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Transaction',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                  ),
                  TextButton.icon(
                    onPressed: _loadTestCase,
                    icon: const Icon(Icons.science, size: 18),
                    label: const Text('Cas Benali'),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _montantController,
                decoration: const InputDecoration(
                  labelText: 'Montant (DH)',
                  prefixIcon: Icon(Icons.attach_money),
                ),
                keyboardType: TextInputType.number,
                validator: (v) {
                  if (v == null || v.isEmpty) return 'Requis';
                  if (double.tryParse(v) == null) return 'Nombre invalide';
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _ancienneteController,
                decoration: const InputDecoration(
                  labelText: 'Anciennete du compte (mois)',
                  prefixIcon: Icon(Icons.calendar_month),
                ),
                keyboardType: TextInputType.number,
                validator: (v) {
                  if (v == null || v.isEmpty) return 'Requis';
                  if (int.tryParse(v) == null) return 'Entier requis';
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _freq24hController,
                decoration: const InputDecoration(
                  labelText: 'Frequence 24h (nb transactions)',
                  prefixIcon: Icon(Icons.repeat),
                ),
                keyboardType: TextInputType.number,
                validator: (v) {
                  if (v == null || v.isEmpty) return 'Requis';
                  if (int.tryParse(v) == null) return 'Entier requis';
                  return null;
                },
              ),
              const SizedBox(height: 12),
              SwitchListTile(
                title: const Text('Transaction de nuit'),
                subtitle: const Text('Entre 22h et 6h'),
                value: _nuit,
                onChanged: (v) => setState(() => _nuit = v),
                contentPadding: EdgeInsets.zero,
              ),
              const SizedBox(height: 20),
              SizedBox(
                width: double.infinity,
                height: 50,
                child: FilledButton.icon(
                  onPressed: _loading ? null : _predict,
                  icon: _loading
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Icon(Icons.search),
                  label: Text(_loading ? 'Analyse...' : 'Analyser'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildResult() {
    final isFraud = _result!['fraude'] == true;
    final proba = (_result!['probabilite'] as num).toDouble();
    final version = _result!['version'] ?? '';
    final hote = _result!['hote'] ?? '';

    return Card(
      color: isFraud ? Colors.red.shade50 : Colors.green.shade50,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          children: [
            Icon(
              isFraud ? Icons.warning_rounded : Icons.verified_rounded,
              size: 56,
              color: isFraud ? Colors.red : Colors.green,
            ),
            const SizedBox(height: 12),
            Text(
              isFraud ? 'FRAUDE DETECTEE' : 'TRANSACTION NORMALE',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: isFraud ? Colors.red.shade800 : Colors.green.shade800,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              'Probabilite: ${(proba * 100).toStringAsFixed(2)}%',
              style: const TextStyle(fontSize: 16),
            ),
            const SizedBox(height: 16),
            _buildProbaBar(proba, isFraud),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                _buildInfoChip('Version', version.toString()),
                const SizedBox(width: 8),
                _buildInfoChip('Pod', hote.toString()),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildProbaBar(double proba, bool isFraud) {
    return Column(
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: LinearProgressIndicator(
            value: proba,
            minHeight: 12,
            backgroundColor: Colors.grey.shade200,
            color: isFraud ? Colors.red : Colors.green,
          ),
        ),
        const SizedBox(height: 4),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text('0%', style: TextStyle(fontSize: 11, color: Colors.grey.shade600)),
            Text('Seuil 50%', style: TextStyle(fontSize: 11, color: Colors.grey.shade600)),
            Text('100%', style: TextStyle(fontSize: 11, color: Colors.grey.shade600)),
          ],
        ),
      ],
    );
  }

  Widget _buildInfoChip(String label, String value) {
    return Chip(
      avatar: null,
      label: Text('$label: $value', style: const TextStyle(fontSize: 12)),
      backgroundColor: Colors.white,
      side: BorderSide(color: Colors.grey.shade300),
    );
  }

  Widget _buildError() {
    return Card(
      color: Colors.orange.shade50,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            const Icon(Icons.error_outline, color: Colors.orange),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                _error!,
                style: TextStyle(color: Colors.orange.shade800),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showSettingsDialog() {
    final controller = TextEditingController(text: _apiUrl);
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Parametres API'),
        content: TextField(
          controller: controller,
          decoration: const InputDecoration(
            labelText: 'URL de l\'API',
            hintText: 'http://localhost:8000',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Annuler'),
          ),
          FilledButton(
            onPressed: () {
              setState(() {
                _apiUrl = controller.text.trimRight();
                _apiConnected = null;
              });
              Navigator.pop(ctx);
              _checkHealth();
            },
            child: const Text('Enregistrer'),
          ),
        ],
      ),
    );
  }
}
