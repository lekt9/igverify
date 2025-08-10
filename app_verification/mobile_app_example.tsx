// React Native Example App with Instagram Verification
// This shows how a mobile app would integrate Instagram verification

import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Alert,
  ScrollView,
  ActivityIndicator,
  Image,
  Clipboard,
  Linking
} from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';

const API_BASE = 'http://localhost:8001/api';

// Types
interface User {
  id: number;
  username: string;
  email: string;
  verified_instagram?: string;
  instagram_accounts: InstagramAccount[];
}

interface InstagramAccount {
  instagram_username: string;
  verification_status: string;
  verification_id?: string;
  verified_at?: string;
  trust_score: number;
}

interface VerificationResponse {
  success: boolean;
  verification_id?: string;
  token?: string;
  message: string;
  next_step?: string;
}

// API Service
class ApiService {
  private token: string | null = null;

  async setToken(token: string) {
    this.token = token;
    await AsyncStorage.setItem('auth_token', token);
  }

  async getToken() {
    if (!this.token) {
      this.token = await AsyncStorage.getItem('auth_token');
    }
    return this.token;
  }

  async request(endpoint: string, options: RequestInit = {}) {
    const token = await this.getToken();
    
    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        ...options.headers,
      },
    });

    if (!response.ok) {
      throw new Error(`API Error: ${response.status}`);
    }

    return response.json();
  }

  async login(username: string, password: string) {
    const data = await this.request('/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    
    if (data.access_token) {
      await this.setToken(data.access_token);
    }
    
    return data;
  }

  async signup(username: string, email: string, password: string) {
    const data = await this.request('/signup', {
      method: 'POST',
      body: JSON.stringify({ username, email, password }),
    });
    
    if (data.access_token) {
      await this.setToken(data.access_token);
    }
    
    return data;
  }

  async getMe(): Promise<User> {
    return this.request('/me');
  }

  async linkInstagram(instagram_username: string, method: string = 'bio'): Promise<VerificationResponse> {
    return this.request('/instagram/link', {
      method: 'POST',
      body: JSON.stringify({ 
        instagram_username, 
        verification_method: method 
      }),
    });
  }

  async checkVerification(verification_id: string) {
    return this.request(`/instagram/verify/${verification_id}`);
  }

  async unlinkInstagram(instagram_username: string) {
    return this.request(`/instagram/unlink/${instagram_username}`, {
      method: 'DELETE',
    });
  }
}

const api = new ApiService();

// Login Screen Component
const LoginScreen: React.FC<{ onLogin: () => void }> = ({ onLogin }) => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [email, setEmail] = useState('');
  const [isSignup, setIsSignup] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      if (isSignup) {
        await api.signup(username, email, password);
      } else {
        await api.login(username, password);
      }
      onLogin();
    } catch (error) {
      Alert.alert('Error', error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>
        {isSignup ? 'Create Account' : 'Login'}
      </Text>
      
      <TextInput
        style={styles.input}
        placeholder="Username"
        value={username}
        onChangeText={setUsername}
        autoCapitalize="none"
      />
      
      {isSignup && (
        <TextInput
          style={styles.input}
          placeholder="Email"
          value={email}
          onChangeText={setEmail}
          keyboardType="email-address"
          autoCapitalize="none"
        />
      )}
      
      <TextInput
        style={styles.input}
        placeholder="Password"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
      />
      
      <TouchableOpacity 
        style={styles.button}
        onPress={handleSubmit}
        disabled={loading}
      >
        {loading ? (
          <ActivityIndicator color="white" />
        ) : (
          <Text style={styles.buttonText}>
            {isSignup ? 'Sign Up' : 'Login'}
          </Text>
        )}
      </TouchableOpacity>
      
      <TouchableOpacity onPress={() => setIsSignup(!isSignup)}>
        <Text style={styles.linkText}>
          {isSignup 
            ? 'Already have an account? Login' 
            : "Don't have an account? Sign Up"}
        </Text>
      </TouchableOpacity>
    </View>
  );
};

// Instagram Verification Component
const InstagramVerification: React.FC<{ user: User; onUpdate: () => void }> = ({ user, onUpdate }) => {
  const [instagramUsername, setInstagramUsername] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [verificationData, setVerificationData] = useState<VerificationResponse | null>(null);
  const [checkingStatus, setCheckingStatus] = useState(false);
  const [selectedMethod, setSelectedMethod] = useState('bio');

  const methods = [
    { id: 'bio', name: 'Bio Verification', desc: 'Add a code to your bio' },
    { id: 'dm', name: 'DM Verification', desc: 'Reply to a DM with code' },
    { id: 'comment', name: 'Comment Verification', desc: 'Comment on a post' },
  ];

  const startVerification = async () => {
    if (!instagramUsername) {
      Alert.alert('Error', 'Please enter your Instagram username');
      return;
    }

    setVerifying(true);
    try {
      const response = await api.linkInstagram(instagramUsername, selectedMethod);
      setVerificationData(response);
      
      if (response.token) {
        // Copy token to clipboard for bio method
        Clipboard.setString(response.token);
        Alert.alert(
          'Token Copied!', 
          `Token "${response.token}" has been copied to your clipboard. Add it to your Instagram bio.`
        );
      }
      
      // Start polling for verification status
      if (response.verification_id) {
        pollVerificationStatus(response.verification_id);
      }
    } catch (error) {
      Alert.alert('Error', error.message);
    } finally {
      setVerifying(false);
    }
  };

  const pollVerificationStatus = async (verificationId: string) => {
    let attempts = 0;
    const maxAttempts = 30; // 5 minutes with 10 second intervals
    
    const checkStatus = async () => {
      if (attempts >= maxAttempts) {
        Alert.alert('Timeout', 'Verification timed out. Please try again.');
        return;
      }
      
      setCheckingStatus(true);
      try {
        const result = await api.checkVerification(verificationId);
        
        if (result.verified) {
          Alert.alert('Success!', 'Your Instagram account has been verified!');
          onUpdate();
          setVerificationData(null);
        } else if (result.status === 'pending') {
          attempts++;
          setTimeout(checkStatus, 10000); // Check every 10 seconds
        } else {
          Alert.alert('Verification Failed', result.message);
        }
      } catch (error) {
        console.error('Error checking status:', error);
      } finally {
        setCheckingStatus(false);
      }
    };
    
    checkStatus();
  };

  const openInstagram = () => {
    Linking.openURL(`https://instagram.com/${instagramUsername}`);
  };

  return (
    <View style={styles.section}>
      <Text style={styles.sectionTitle}>Link Instagram Account</Text>
      
      {!verificationData ? (
        <>
          <Text style={styles.label}>Select Verification Method:</Text>
          {methods.map(method => (
            <TouchableOpacity
              key={method.id}
              style={[
                styles.methodCard,
                selectedMethod === method.id && styles.methodCardSelected
              ]}
              onPress={() => setSelectedMethod(method.id)}
            >
              <Text style={styles.methodName}>{method.name}</Text>
              <Text style={styles.methodDesc}>{method.desc}</Text>
            </TouchableOpacity>
          ))}
          
          <TextInput
            style={styles.input}
            placeholder="Instagram username (without @)"
            value={instagramUsername}
            onChangeText={setInstagramUsername}
            autoCapitalize="none"
          />
          
          <TouchableOpacity 
            style={styles.button}
            onPress={startVerification}
            disabled={verifying}
          >
            {verifying ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.buttonText}>Start Verification</Text>
            )}
          </TouchableOpacity>
        </>
      ) : (
        <View style={styles.verificationStatus}>
          <Text style={styles.statusTitle}>Verification in Progress</Text>
          
          {verificationData.token && (
            <View style={styles.tokenBox}>
              <Text style={styles.tokenLabel}>Your verification token:</Text>
              <Text style={styles.token}>{verificationData.token}</Text>
              <TouchableOpacity 
                style={styles.copyButton}
                onPress={() => {
                  Clipboard.setString(verificationData.token!);
                  Alert.alert('Copied!', 'Token copied to clipboard');
                }}
              >
                <Text style={styles.copyButtonText}>Copy Token</Text>
              </TouchableOpacity>
            </View>
          )}
          
          <Text style={styles.instructions}>
            {verificationData.next_step}
          </Text>
          
          <TouchableOpacity 
            style={styles.instagramButton}
            onPress={openInstagram}
          >
            <Text style={styles.buttonText}>Open Instagram</Text>
          </TouchableOpacity>
          
          {checkingStatus && (
            <View style={styles.checking}>
              <ActivityIndicator />
              <Text style={styles.checkingText}>Checking verification status...</Text>
            </View>
          )}
          
          <TouchableOpacity 
            style={[styles.button, styles.cancelButton]}
            onPress={() => setVerificationData(null)}
          >
            <Text style={styles.buttonText}>Cancel</Text>
          </TouchableOpacity>
        </View>
      )}
    </View>
  );
};

// Main Profile Screen
const ProfileScreen: React.FC = () => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const loadUser = async () => {
    try {
      const userData = await api.getMe();
      setUser(userData);
    } catch (error) {
      console.error('Error loading user:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUser();
  }, []);

  const handleUnlink = async (instagram_username: string) => {
    Alert.alert(
      'Unlink Account',
      `Are you sure you want to unlink @${instagram_username}?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Unlink',
          style: 'destructive',
          onPress: async () => {
            try {
              await api.unlinkInstagram(instagram_username);
              loadUser();
            } catch (error) {
              Alert.alert('Error', error.message);
            }
          },
        },
      ]
    );
  };

  if (loading) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  if (!user) {
    return (
      <View style={styles.container}>
        <Text>Error loading profile</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.username}>@{user.username}</Text>
        <Text style={styles.email}>{user.email}</Text>
        
        {user.verified_instagram && (
          <View style={styles.verifiedBadge}>
            <Text style={styles.verifiedText}>✓ @{user.verified_instagram}</Text>
          </View>
        )}
      </View>
      
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Linked Instagram Accounts</Text>
        
        {user.instagram_accounts.length === 0 ? (
          <Text style={styles.emptyText}>No Instagram accounts linked</Text>
        ) : (
          user.instagram_accounts.map((account) => (
            <View key={account.instagram_username} style={styles.accountCard}>
              <View style={styles.accountInfo}>
                <Text style={styles.accountUsername}>
                  @{account.instagram_username}
                </Text>
                <Text style={[
                  styles.accountStatus,
                  account.verification_status === 'verified' && styles.verified
                ]}>
                  {account.verification_status === 'verified' ? '✓ Verified' : 'Pending'}
                </Text>
                {account.trust_score > 0 && (
                  <Text style={styles.trustScore}>
                    Trust Score: {account.trust_score}
                  </Text>
                )}
              </View>
              
              <TouchableOpacity
                onPress={() => handleUnlink(account.instagram_username)}
                style={styles.unlinkButton}
              >
                <Text style={styles.unlinkText}>Unlink</Text>
              </TouchableOpacity>
            </View>
          ))
        )}
      </View>
      
      <InstagramVerification user={user} onUpdate={loadUser} />
    </ScrollView>
  );
};

// Main App Component
const App: React.FC = () => {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [checkingAuth, setCheckingAuth] = useState(true);

  useEffect(() => {
    checkAuthStatus();
  }, []);

  const checkAuthStatus = async () => {
    try {
      const token = await AsyncStorage.getItem('auth_token');
      if (token) {
        api.setToken(token);
        // Verify token is still valid
        await api.getMe();
        setIsLoggedIn(true);
      }
    } catch (error) {
      // Token invalid or expired
      await AsyncStorage.removeItem('auth_token');
    } finally {
      setCheckingAuth(false);
    }
  };

  if (checkingAuth) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  return isLoggedIn ? (
    <ProfileScreen />
  ) : (
    <LoginScreen onLogin={() => setIsLoggedIn(true)} />
  );
};

// Styles
const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
    padding: 20,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    marginBottom: 30,
    textAlign: 'center',
  },
  input: {
    backgroundColor: 'white',
    padding: 15,
    borderRadius: 10,
    marginBottom: 15,
    fontSize: 16,
  },
  button: {
    backgroundColor: '#E4405F',
    padding: 15,
    borderRadius: 10,
    alignItems: 'center',
    marginBottom: 15,
  },
  buttonText: {
    color: 'white',
    fontSize: 16,
    fontWeight: 'bold',
  },
  linkText: {
    color: '#E4405F',
    textAlign: 'center',
    marginTop: 10,
  },
  header: {
    backgroundColor: 'white',
    padding: 20,
    borderRadius: 10,
    marginBottom: 20,
  },
  username: {
    fontSize: 24,
    fontWeight: 'bold',
  },
  email: {
    fontSize: 16,
    color: '#666',
    marginTop: 5,
  },
  verifiedBadge: {
    backgroundColor: '#4CAF50',
    padding: 10,
    borderRadius: 20,
    marginTop: 10,
    alignSelf: 'flex-start',
  },
  verifiedText: {
    color: 'white',
    fontWeight: 'bold',
  },
  section: {
    backgroundColor: 'white',
    padding: 20,
    borderRadius: 10,
    marginBottom: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 15,
  },
  emptyText: {
    color: '#999',
    fontStyle: 'italic',
  },
  accountCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 15,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    marginBottom: 10,
  },
  accountInfo: {
    flex: 1,
  },
  accountUsername: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  accountStatus: {
    fontSize: 14,
    color: '#999',
    marginTop: 5,
  },
  verified: {
    color: '#4CAF50',
  },
  trustScore: {
    fontSize: 12,
    color: '#666',
    marginTop: 3,
  },
  unlinkButton: {
    padding: 10,
  },
  unlinkText: {
    color: '#FF5252',
  },
  label: {
    fontSize: 14,
    color: '#666',
    marginBottom: 10,
  },
  methodCard: {
    padding: 15,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    marginBottom: 10,
    borderWidth: 2,
    borderColor: 'transparent',
  },
  methodCardSelected: {
    borderColor: '#E4405F',
    backgroundColor: '#fff',
  },
  methodName: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  methodDesc: {
    fontSize: 14,
    color: '#666',
    marginTop: 5,
  },
  verificationStatus: {
    alignItems: 'center',
  },
  statusTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 20,
  },
  tokenBox: {
    backgroundColor: '#f0f0f0',
    padding: 20,
    borderRadius: 10,
    marginBottom: 20,
    width: '100%',
  },
  tokenLabel: {
    fontSize: 14,
    color: '#666',
    marginBottom: 10,
  },
  token: {
    fontSize: 24,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 10,
  },
  copyButton: {
    backgroundColor: '#333',
    padding: 10,
    borderRadius: 5,
    alignItems: 'center',
  },
  copyButtonText: {
    color: 'white',
    fontSize: 14,
  },
  instructions: {
    fontSize: 16,
    textAlign: 'center',
    marginBottom: 20,
    paddingHorizontal: 20,
  },
  instagramButton: {
    backgroundColor: '#833AB4',
    padding: 15,
    borderRadius: 10,
    alignItems: 'center',
    marginBottom: 15,
    width: '100%',
  },
  checking: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 15,
  },
  checkingText: {
    marginLeft: 10,
    color: '#666',
  },
  cancelButton: {
    backgroundColor: '#999',
  },
});

export default App;