import ast
import random
import os
import shutil

class Fuzzer:
    """
    Injecteur de fautes avancé utilisant l'AST (Abstract Syntax Tree) pour modifier le code.
    """
    def __init__(self, target_dir):
        self.target_dir = target_dir
        self.backup_dir = target_dir + "_backup"
        self.files_to_fuzz = ["models.py", "routes.py", "utils.py", "requirements.txt"]

    def backup(self):
        """Crée une sauvegarde du code sain."""
        if os.path.exists(self.backup_dir):
            shutil.rmtree(self.backup_dir)
        shutil.copytree(self.target_dir, self.backup_dir)

    def restore(self):
        """Restaure le code depuis la sauvegarde."""
        if os.path.exists(self.target_dir):
            shutil.rmtree(self.target_dir)
        shutil.copytree(self.backup_dir, self.target_dir)

    def _get_random_file(self):
        # Exclude requirements.txt from random selection for code faults
        code_files = [f for f in self.files_to_fuzz if f.endswith('.py')]
        filename = random.choice(code_files)
        return os.path.join(self.target_dir, filename)

    def inject_syntax_error(self):
        """Supprime un caractère aléatoire critique (:, ), ])."""
        filepath = self._get_random_file()
        with open(filepath, "r") as f:
            content = f.read()
        
        # Find all colons
        indices = [i for i, char in enumerate(content) if char == ":"]
        if not indices:
            return "No colon found to delete"
            
        idx = random.choice(indices)
        new_content = content[:idx] + content[idx+1:]
        
        with open(filepath, "w") as f:
            f.write(new_content)
        return f"Syntax Error: Deleted colon in {os.path.basename(filepath)}"

    def inject_logic_error(self):
        """Inverse un opérateur de comparaison via AST."""
        filepath = self._get_random_file()
        with open(filepath, "r") as f:
            tree = ast.parse(f.read())
            
        class LogicInjector(ast.NodeTransformer):
            def __init__(self):
                self.injected = False
                
            def visit_Compare(self, node):
                if self.injected: return node
                # Flip == to !=
                if isinstance(node.ops[0], ast.Eq):
                    node.ops[0] = ast.NotEq()
                    self.injected = True
                # Flip != to ==
                elif isinstance(node.ops[0], ast.NotEq):
                    node.ops[0] = ast.Eq()
                    self.injected = True
                return node

        transformer = LogicInjector()
        new_tree = transformer.visit(tree)
        
        if transformer.injected:
            with open(filepath, "w") as f:
                f.write(ast.unparse(new_tree))
            return f"Logic Error: Flipped comparison in {os.path.basename(filepath)}"
        return "Logic Error: No comparison found to flip"

    def inject_timeout_error(self):
        """Injecte un time.sleep(5) au début d'une fonction aléatoire."""
        filepath = self._get_random_file()
        with open(filepath, "r") as f:
            tree = ast.parse(f.read())
            
        class TimeoutInjector(ast.NodeTransformer):
            def __init__(self):
                self.injected = False
                
            def visit_FunctionDef(self, node):
                if self.injected: return node
                self.injected = True
                
                # Create time.sleep(5) node
                sleep_call = ast.Expr(
                    value=ast.Call(
                        func=ast.Attribute(
                            value=ast.Name(id='time', ctx=ast.Load()),
                            attr='sleep',
                            ctx=ast.Load()
                        ),
                        args=[ast.Constant(value=5)],
                        keywords=[]
                    )
                )
                node.body.insert(0, sleep_call)
                return node

        transformer = TimeoutInjector()
        new_tree = transformer.visit(tree)
        
        if transformer.injected:
            # We also need to ensure 'import time' is at the top
            code = ast.unparse(new_tree)
            code = "import time\n" + code
            with open(filepath, "w") as f:
                f.write(code)
            return f"Timeout Error: Injected sleep in {os.path.basename(filepath)}"
        return "Timeout Error: No function found"

    def inject_dependency_error(self):
        """Modifie une version dans requirements.txt pour une version inexistante."""
        filepath = os.path.join(self.target_dir, "requirements.txt")
        if not os.path.exists(filepath):
            return "Dependency Error: requirements.txt not found"
            
        with open(filepath, "r") as f:
            lines = f.readlines()
            
        # Filter lines with ==
        valid_indices = [i for i, line in enumerate(lines) if "==" in line]
        if not valid_indices:
            return "Dependency Error: No versioned package found"
            
        idx = random.choice(valid_indices)
        parts = lines[idx].split("==")
        package = parts[0]
        # Change version to something unlikely
        lines[idx] = f"{package}==99.99.99\n"
        
        with open(filepath, "w") as f:
            f.writelines(lines)
            
        return f"Dependency Error: Changed version of {package} in requirements.txt"

    def inject_missing_commit(self):
        """Commente une ligne db.session.commit() pour créer un bug silencieux."""
        # Only works on routes.py usually
        filepath = os.path.join(self.target_dir, "routes.py")
        if not os.path.exists(filepath):
            return "Logic Error: routes.py not found"
            
        with open(filepath, "r") as f:
            lines = f.readlines()
            
        indices = [i for i, line in enumerate(lines) if "db.session.commit()" in line and not line.strip().startswith("#")]
        if not indices:
            return "Logic Error: No commit found to remove"
            
        idx = random.choice(indices)
        lines[idx] = lines[idx].replace("db.session.commit()", "# db.session.commit() # FAULT INJECTION")
        
        with open(filepath, "w") as f:
            f.writelines(lines)
        return f"Logic Error: Removed db.session.commit() in routes.py"

    def inject_status_code_error(self):
        """Change un code de statut 201 en 200 ou inversement."""
        filepath = os.path.join(self.target_dir, "routes.py")
        with open(filepath, "r") as f:
            content = f.read()
            
        if "201" in content:
            new_content = content.replace("201", "200", 1) # Replace first occurrence
            msg = "Logic Error: Changed 201 to 200 in routes.py"
        elif "200" in content:
            new_content = content.replace("200", "201", 1)
            msg = "Logic Error: Changed 200 to 201 in routes.py"
        else:
            return "Logic Error: No status code found"
            
        with open(filepath, "w") as f:
            f.write(new_content)
        return msg

    def inject_regex_error(self):
        """Sabote une expression régulière dans utils.py."""
        filepath = os.path.join(self.target_dir, "utils.py")
        if not os.path.exists(filepath):
            return "Hard Error: utils.py not found"
            
        with open(filepath, "r") as f:
            content = f.read()
            
        # Look for regex pattern (assuming standard email regex)
        if r"[^@]+@[^@]+\.[^@]+" in content:
            # Remove the @ check
            new_content = content.replace(r"[^@]+@[^@]+\.[^@]+", r"[^@]+[^@]+\.[^@]+")
            msg = "Hard Error: Broke email regex in utils.py"
        elif "@" in content:
             # Fallback simple replace
            new_content = content.replace("@", "")
            msg = "Hard Error: Removed @ from regex/string in utils.py"
        else:
            return "Hard Error: No regex found"
            
        with open(filepath, "w") as f:
            f.write(new_content)
        return msg

    def inject_math_error(self):
        """Modifie une formule mathématique (division par zéro ou logique fausse)."""
        filepath = os.path.join(self.target_dir, "utils.py")
        with open(filepath, "r") as f:
            content = f.read()
            
        if "len(todos)" in content:
            # Change division to be risky or wrong
            new_content = content.replace("len(todos)", "len(todos) - 1")
            msg = "Hard Error: Changed denominator in utils.py (Risk of ZeroDivisionError)"
        elif "* 100" in content:
            new_content = content.replace("* 100", "* 0")
            msg = "Hard Error: Multiplied by 0 in utils.py"
        else:
            return "Hard Error: No math found"
            
        with open(filepath, "w") as f:
            f.write(new_content)
        return msg

    def inject_variable_deletion(self):
        """Supprime l'initialisation d'une variable."""
        filepath = os.path.join(self.target_dir, "routes.py")
        with open(filepath, "r") as f:
            lines = f.readlines()
            
        # Find a variable assignment inside a function
        indices = [i for i, line in enumerate(lines) if " = " in line and "def " not in line and "class " not in line]
        if not indices:
            return "Hard Error: No variable assignment found"
            
        idx = random.choice(indices)
        # Comment out the line
        lines[idx] = f"# {lines[idx]}"
        
        with open(filepath, "w") as f:
            f.writelines(lines)
        return f"Hard Error: Deleted variable assignment in routes.py line {idx+1}"

    def inject_random_fault(self):
        """Choisit une faute au hasard."""
        faults = [
            self.inject_syntax_error, 
            self.inject_logic_error, 
            self.inject_timeout_error,
            self.inject_dependency_error,
            self.inject_missing_commit,
            self.inject_status_code_error,
            self.inject_regex_error,
            self.inject_math_error,
            self.inject_variable_deletion
        ]
        fault = random.choice(faults)
        return fault()
