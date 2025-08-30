'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { 
  BeakerIcon, 
  CpuChipIcon, 
  GlobeAltIcon, 
  LightBulbIcon,
  ArrowRightIcon,
  PlayIcon
} from '@heroicons/react/24/outline';
import Link from 'next/link';

export default function HomePage() {
  const [isHovered, setIsHovered] = useState<string | null>(null);

  const features = [
    {
      id: 'autonomous',
      icon: CpuChipIcon,
      title: 'Autonomous AI Agents',
      description: 'Self-directed agents that discover, analyze, and synthesize scientific research without human intervention.',
      color: 'from-blue-500 to-cyan-500'
    },
    {
      id: 'realtime',
      icon: LightBulbIcon,
      title: 'Real-time Collaboration',
      description: 'Live WebSocket connections enable instant updates and seamless collaboration between researchers and agents.',
      color: 'from-purple-500 to-pink-500'
    },
    {
      id: 'decentralized',
      icon: GlobeAltIcon,
      title: 'Decentralized Knowledge',
      description: 'Blockchain-verified knowledge graph ensures data integrity and enables trustless research collaboration.',
      color: 'from-green-500 to-emerald-500'
    },
    {
      id: 'research',
      icon: BeakerIcon,
      title: 'Advanced Research',
      description: 'Multi-source paper discovery from arXiv, PubMed, and other databases with intelligent relevance scoring.',
      color: 'from-orange-500 to-red-500'
    }
  ];

  const stats = [
    { label: 'Research Papers Analyzed', value: '10,000+' },
    { label: 'Active AI Agents', value: '25' },
    { label: 'Research Domains', value: '15+' },
    { label: 'Collaboration Networks', value: '500+' }
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-blue-900 to-purple-900">
      {/* Navigation */}
      <nav className="relative z-10 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-400 to-purple-500 rounded-lg flex items-center justify-center">
              <CpuChipIcon className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-bold text-white">Agentics</span>
          </div>
          
          <div className="flex items-center space-x-6">
            <Link href="/dashboard" className="text-gray-300 hover:text-white transition-colors">
              Dashboard
            </Link>
            <Link href="/agents" className="text-gray-300 hover:text-white transition-colors">
              Agents
            </Link>
            <Link href="/research" className="text-gray-300 hover:text-white transition-colors">
              Research
            </Link>
            <Link href="/dashboard" className="btn-primary">
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <div className="relative px-6 py-20">
        <div className="max-w-7xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
          >
            <h1 className="text-5xl md:text-7xl font-bold text-white mb-6">
              Decentralized
              <span className="block text-gradient bg-gradient-to-r from-blue-400 via-purple-500 to-pink-500 bg-clip-text text-transparent">
                Research Assistant
              </span>
            </h1>
            
            <p className="text-xl md:text-2xl text-gray-300 mb-8 max-w-4xl mx-auto">
              Autonomous AI agents that discover, analyze, and synthesize scientific research 
              in a decentralized, collaborative environment powered by blockchain technology.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
              <Link href="/dashboard" className="btn-primary text-lg px-8 py-3 group">
                Launch Dashboard
                <ArrowRightIcon className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
              </Link>
              
              <button className="inline-flex items-center text-white hover:text-blue-300 transition-colors">
                <PlayIcon className="w-5 h-5 mr-2" />
                Watch Demo
              </button>
            </div>
          </motion.div>
        </div>
      </div>

      {/* Stats Section */}
      <div className="relative px-6 py-16">
        <div className="max-w-7xl mx-auto">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            {stats.map((stat, index) => (
              <motion.div
                key={stat.label}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                className="text-center"
              >
                <div className="text-3xl md:text-4xl font-bold text-white mb-2">
                  {stat.value}
                </div>
                <div className="text-gray-400 text-sm md:text-base">
                  {stat.label}
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="relative px-6 py-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Cutting-Edge Capabilities
            </h2>
            <p className="text-xl text-gray-300 max-w-3xl mx-auto">
              Built with modern technologies to demonstrate expertise in autonomous agents, 
              real-time systems, and decentralized infrastructure.
            </p>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {features.map((feature, index) => (
              <motion.div
                key={feature.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                onHoverStart={() => setIsHovered(feature.id)}
                onHoverEnd={() => setIsHovered(null)}
                className="relative group"
              >
                <div className="glass rounded-2xl p-8 h-full border border-white/10 hover:border-white/20 transition-all duration-300">
                  <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${feature.color} flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300`}>
                    <feature.icon className="w-6 h-6 text-white" />
                  </div>
                  
                  <h3 className="text-2xl font-bold text-white mb-4">
                    {feature.title}
                  </h3>
                  
                  <p className="text-gray-300 leading-relaxed">
                    {feature.description}
                  </p>
                  
                  {isHovered === feature.id && (
                    <motion.div
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      className="absolute bottom-8 right-8"
                    >
                      <ArrowRightIcon className="w-5 h-5 text-blue-400" />
                    </motion.div>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* Technology Stack */}
      <div className="relative px-6 py-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Modern Technology Stack
            </h2>
            <p className="text-xl text-gray-300 max-w-3xl mx-auto">
              Demonstrating proficiency in the latest technologies for agentic applications.
            </p>
          </motion.div>

          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
            {[
              'Python', 'FastAPI', 'Next.js', 'TypeScript', 'Docker', 'Kubernetes',
              'Redis', 'PostgreSQL', 'WebSocket', 'Blockchain', 'IPFS', 'LangChain'
            ].map((tech, index) => (
              <motion.div
                key={tech}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.4, delay: index * 0.05 }}
                className="glass rounded-lg p-4 text-center border border-white/10 hover:border-white/20 transition-all duration-300 hover:scale-105"
              >
                <div className="text-white font-medium">{tech}</div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className="relative px-6 py-20">
        <div className="max-w-4xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            className="glass rounded-2xl p-12 border border-white/10"
          >
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-6">
              Ready to Explore Autonomous Research?
            </h2>
            <p className="text-xl text-gray-300 mb-8">
              Experience the future of scientific discovery with AI agents that work 
              autonomously to advance human knowledge.
            </p>
            <Link href="/dashboard" className="btn-primary text-lg px-8 py-3 group">
              Start Exploring
              <ArrowRightIcon className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
            </Link>
          </motion.div>
        </div>
      </div>

      {/* Footer */}
      <footer className="relative px-6 py-12 border-t border-white/10">
        <div className="max-w-7xl mx-auto text-center">
          <div className="flex items-center justify-center space-x-2 mb-4">
            <div className="w-6 h-6 bg-gradient-to-br from-blue-400 to-purple-500 rounded-lg flex items-center justify-center">
              <CpuChipIcon className="w-4 h-4 text-white" />
            </div>
            <span className="text-lg font-bold text-white">Agentics</span>
          </div>
          <p className="text-gray-400">
            Built to demonstrate expertise in autonomous AI agents and decentralized systems
          </p>
          <p className="text-gray-500 text-sm mt-2">
            © 2024 Agentic Application Developer. All rights reserved.
          </p>
        </div>
      </footer>
    </div>
  );
}
